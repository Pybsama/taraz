"""گام ۴۶۹ (Lane 1) — بستن نقص‌های D1 تا D6 خانوادهٔ
Lidar/ابر نقطه‌ای در fuzz466-fa.md، با سند MathWorks.

D1 دیسپچ متدی و class بسته شد: pc.select و
pc.findPointsInROI و pc.removeInvalidPoints روی ابر کار
می‌کنند (دستگیرهٔ متد در میدان ساختار خانه؛ روش‌ها در
fieldnames دیده می‌شوند و isequal ابر با خودش به سبب
دستگیره‌ها نادرست است — ماندهٔ صادقانه) و class و isa نام
pointCloud و lidarScan و lidarParameters و
blockedPointCloud و مدل‌ها و tform را می‌گویند؛ ورودی
دیگر به تابع اصلی خانه می‌رسد.
D2 ابر سازمان‌یافته M×N×3 و IsOrganized و pcorganize
(تصویر کروی روی زاویه‌های پرتو) و lidarParameters هر سه
صورت مستند ساخته شد؛ زاویه‌های پرتوی حسگر نام‌دار تقریب
یکنواخت روی FoV مستند حسگر است، نه جدول کارخانه‌ای.
D3 random از جریان RNG خانه (it._rng، با rng بذرپذیر) و
nonuniformGridSample اکت‌تری با نمایندهٔ نزدیک مرکز برگ
است؛ خروجی زیرمجموعهٔ نقطه‌های ورودی و حداکثر
maxNumPoints است.
D4 هر ۱۵ همسایهٔ کاتالوگ ساخته شد: pcshow و
pcregistericp و pcregisterndt و pcregistercpd و
pcorganize و lidarParameters و pc2scan و pcfitcuboid و
segmentGroundFromLidarData و pccat و pcalign و pcmedian
و pcbin و blockedPointCloud و lidarScan؛ به‌علاوهٔ
getblock مستند blockedPointCloud و gather روی آن.
pcshow گرافیک خانه است: تصویر ASCII روی صفحهٔ عمود بر
VerticalAxis، نه نمایش سه‌بعدی MATLAB.
D5 PLY و PCD باینری (و PCD فشردهٔ LZF) و Encoding
binary/compressed ساخته شد؛ pcread و pcwrite مستند فقط
PLY/PCD‌اند و LAS/PCAP خطای نام‌دار به lasFileReader و
velodyneFileReader می‌دهند (آن دو ساخته نشده‌اند).
پیش‌فرض Encoding در خانه ascii ماند (قرارداد گام ۴۶۶).
D6 گزینه‌های Confidence و MaxNumTrials و sampleIndices
برازش‌های RANSAC پذیرفته می‌شوند و نمونه‌برداری از
جریان RNG خانه است؛ محور استوانه بی ReferenceVector از
میان سه محور PCA بهترین درون‌نهاده را می‌گیرد.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده): پیش‌فرض‌های
pcmedian (FilterSize خانه 5 و Radius خانه دو برابر
میانهٔ فاصلهٔ نزدیک‌ترین همسایه) و ElevationAngleDelta
خانه 10 و MaxIterations ثبت‌ها خانه است؛ planeToPlane
تقریب pointToPlane با نرمال هر دو ابر است؛ Nonrigid در
CPD میدان جابه‌جایی ساختار خانه است.
"""

import math
import os
import struct as _struct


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

    import mr as _mr
    ORIG = {n: _mr.BUILTINS[n] for n in (
        "class", "isa", "pcdenoise", "gather", "plot", "gca")
        if n in _mr.BUILTINS}
    ORIG_HELP = {n: _mr.BUILTIN_HELP.get(n, "") for n in ORIG}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def mat(name, v, what="ورودی", finite=True, nd=False):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} ماتریس عددی حقیقی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی حقیقی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim == 1:
            a = a.reshape(1, -1)
        if (a.ndim > 3 if nd else a.ndim != 2) or \
                (finite and not np.all(np.isfinite(a))):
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

    def rng_of(it):
        r = getattr(it, "_rng", None)
        return r if r is not None else np.random.default_rng()

    # ---------- point cloud core (organized + methods) ----------
    METHODS = ("select", "removeInvalidPoints", "findPointsInROI")

    def inject_methods(pc):
        for m in METHODS:
            if m not in pc.fields:
                pc.fields.append(m)
            body = ("call", m, [("var", "self469"),
                                ("cellindex", ("var", "varargin"),
                                 [("colon",)])])
            pc.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self469": pc})
        return pc

    def make_pc(loc, color=None, normal=None, intensity=None):
        loc = np.asarray(loc, dtype=float)
        if loc.ndim == 2:
            loc = loc.reshape(-1, 3)
            org = False
        else:
            org = True
        flat = loc.transpose(1, 0, 2).reshape(-1, 3) if org \
            else loc.reshape(-1, 3)
        n = flat.shape[0]
        fin = flat[np.all(np.isfinite(flat), axis=1)]

        def lim(j):
            if fin.shape[0] == 0:
                return np.array([[np.nan, np.nan]])
            return np.array([[fin[:, j].min(), fin[:, j].max()]])
        d = {"Location": loc, "Count": np.array([[float(n)]]),
             "XLimits": lim(0), "YLimits": lim(1), "ZLimits": lim(2),
             "IsOrganized": np.array([[org]])}
        if color is not None:
            d["Color"] = np.asarray(color, dtype=float)
        if normal is not None:
            d["Normal"] = np.asarray(normal, dtype=float)
        if intensity is not None:
            d["Intensity"] = np.asarray(intensity, dtype=float)
        d["PointCloudClass"] = "pointCloud"
        return inject_methods(struct_of(d))

    def is_pc(v):
        return is_struct(v) and \
            fields(v).get("PointCloudClass") == "pointCloud" and \
            "Location" in fields(v)

    def pc_of(name, v):
        if not is_pc(v):
            err(name, "ورودی pointCloud می‌خواهد")
        return fields(v)

    def org_shape(f):
        loc = np.asarray(f["Location"], dtype=float)
        return loc.shape[:2] if loc.ndim == 3 else None

    def flat_of(f, key="Location"):
        a = np.asarray(f[key], dtype=float)
        if a.ndim == 3:
            return a.transpose(1, 0, 2).reshape(-1, a.shape[2])
        if key == "Intensity" and a.ndim == 2 and \
                org_shape(f) is not None:
            return a.reshape(-1, 1, order="F")
        return a.reshape(a.shape[0], -1)

    def loc_of(name, v):
        return flat_of(pc_of(name, v))

    def subset(f, idx, full=False):
        idx = np.asarray(idx, dtype=int)
        shape = org_shape(f)
        if full and shape is not None:
            m, n = shape
            loc = np.full((m, n, 3), np.nan)
            flat = flat_of(f)
            pos = np.empty_like(loc)
            pos[:] = np.nan
            tmp = np.full((m * n, 3), np.nan)
            tmp[idx] = flat[idx]
            loc = tmp.reshape(n, m, 3).transpose(1, 0, 2)
            kw = {}
            for key, arg in (("Color", "color"),
                             ("Normal", "normal")):
                if key in f:
                    t = np.full((m * n, 3), np.nan)
                    t[idx] = flat_of(f, key)[idx]
                    kw[arg] = t.reshape(n, m, 3).transpose(1, 0, 2)
            if "Intensity" in f:
                t = np.full(m * n, np.nan)
                t[idx] = flat_of(f, "Intensity").ravel()[idx]
                kw["intensity"] = t.reshape(n, m).T
            return make_pc(loc, **kw)
        kw = {}
        for key, arg in (("Color", "color"), ("Normal", "normal"),
                         ("Intensity", "intensity")):
            if key in f:
                a = flat_of(f, key)
                if a.shape[0] == flat_of(f).shape[0]:
                    kw[arg] = a[idx]
        return make_pc(flat_of(f)[idx], **kw)

    def pc_list(name, v):
        """pointCloud array (struct array) or cell of clouds."""
        if is_pc(v):
            return [v]
        if isinstance(v, StructArray):
            out = []
            for d in v.flat_column_major():
                s = StructArray(list(v.fields), [[d]])
                if not is_pc(s):
                    err(name, "آرایهٔ pointCloud می‌خواهد")
                out.append(s)
            return out
        if isinstance(v, CellArray):
            flat = v._nd_flat if v._nd_flat is not None else \
                [c for row in v.data for c in row]
            if not all(is_pc(c) for c in flat):
                err(name, "سلول pointCloud می‌خواهد")
            return list(flat)
        err(name, "آرایهٔ pointCloud می‌خواهد")

    def b_point_cloud(it, a):
        need("pointCloud", a, 1)
        loc = mat("pointCloud", a[0], "xyz", finite=False, nd=True)
        if loc.ndim == 2:
            if loc.shape[1] != 3:
                err("pointCloud", "xyz باید M×3 یا M×N×3 باشد")
            shape = (loc.shape[0],)
        elif loc.ndim == 3 and loc.shape[2] == 3:
            shape = loc.shape[:2]
        else:
            err("pointCloud", "xyz باید M×3 یا M×N×3 باشد")
        o = nv("pointCloud", a[1:], ["Color", "Normal", "Intensity"])
        kw = {}
        for key, arg in (("Color", "color"), ("Normal", "normal")):
            if key in o:
                c = mat("pointCloud", o[key], key, finite=False,
                        nd=True)
                if c.shape != loc.shape:
                    err("pointCloud", f"{key} هم‌اندازهٔ xyz است")
                if key == "Color" and c.size and \
                        (np.nanmin(c) < 0 or np.nanmax(c) > 255):
                    err("pointCloud", "Color در [0,255] است")
                kw[arg] = c
        if "Intensity" in o:
            inten = mat("pointCloud", o["Intensity"], "Intensity",
                        finite=False, nd=True)
            want = shape if len(shape) == 2 else (shape[0], 1)
            if inten.size != int(np.prod(shape)):
                err("pointCloud", "Intensity به شمار نقطه‌هاست")
            kw["intensity"] = inten.reshape(want, order="F") \
                if len(shape) == 2 else inten.reshape(-1, 1)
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

    def nonuniform_idx(loc, maxn):
        """Octree leaves (<= maxn), representative nearest the
        leaf centroid: subset of input, spatially spread."""
        n = loc.shape[0]
        if n <= maxn:
            return np.arange(n)
        leaves = [np.arange(n)]
        while len(leaves) < maxn:
            # split the leaf with the largest spread
            best, best_spread = None, -1.0
            for i, lf in enumerate(leaves):
                if len(lf) < 2:
                    continue
                spread = float(np.max(loc[lf].max(axis=0)
                                      - loc[lf].min(axis=0)))
                if spread > best_spread:
                    best, best_spread = i, spread
            if best is None or best_spread <= 0:
                break
            lf = leaves.pop(best)
            pts = loc[lf]
            axis = int(np.argmax(pts.max(axis=0) - pts.min(axis=0)))
            med = np.median(pts[:, axis])
            left = lf[pts[:, axis] <= med]
            right = lf[pts[:, axis] > med]
            if len(left) == 0 or len(right) == 0:
                order = lf[np.argsort(pts[:, axis])]
                left, right = order[:len(order) // 2], \
                    order[len(order) // 2:]
            leaves.extend([left, right])
        idx = []
        for lf in leaves:
            c = loc[lf].mean(axis=0)
            idx.append(int(lf[np.argmin(
                np.sum((loc[lf] - c) ** 2, axis=1))]))
        return np.sort(np.array(idx))

    def b_downsample(it, a):
        need("pcdownsample", a, 1)
        f = pc_of("pcdownsample", a[0])
        loc = flat_of(f)
        fin = np.all(np.isfinite(loc), axis=1)
        if len(a) == 2 and text_of(a[1]) is not None:
            err("pcdownsample", "روش و پارامترش هر دو می‌آید")
        if len(a) >= 2 and text_of(a[1]) is not None and \
                text_of(a[1]).strip().lower() in (
                    "gridaverage", "random", "nonuniformgridsample"):
            need("pcdownsample", a, 3, 3)
            method = text("pcdownsample", a[1], "method",
                          ["gridAverage", "random",
                           "nonuniformGridSample"])
            param = a[2]
        else:  # name-value form: pcdownsample(pc,random=0.1)
            o = nv("pcdownsample", a[1:],
                   ["gridAverage", "random", "nonuniformGridSample"])
            if len(o) != 1:
                err("pcdownsample", "یک روش نمونه‌برداری بده")
            method, param = next(iter(o.items()))
        if method == "gridAverage":
            step = scalar("pcdownsample", param, "gridStep",
                          positive=True)
            return make_pc(grid_average(loc[fin], step))
        if method == "random":
            pct = scalar("pcdownsample", param, "percentage",
                         positive=True)
            if pct > 1:
                err("pcdownsample", "percentage در (0,1] است")
            k = max(1, int(round(pct * loc.shape[0])))
            idx = np.sort(rng_of(it).choice(
                loc.shape[0], size=k, replace=False))
            return subset(f, idx)
        maxn = scalar("pcdownsample", param, "maxNumPoints",
                      positive=True)
        if maxn != int(maxn):
            err("pcdownsample", "maxNumPoints صحیح است")
        keep = np.flatnonzero(fin)
        idx = keep[nonuniform_idx(loc[fin], int(maxn))]
        return subset(f, np.sort(idx))

    def wrap_pc_multi(name):
        orig = _mr.BUILTINS[name]

        def f(it, a):
            if a and is_pc(a[0]) and org_shape(fields(a[0])):
                err(name, "ابر سازمان‌یافته را نخست "
                          "removeInvalidPoints کن")
            it._nout_stack.append(2)
            try:
                out = orig(it, a)
            finally:
                it._nout_stack.pop()
            vals = list(out) if isinstance(out, tuple) else [out]
            if is_pc(vals[0]):
                inject_methods(vals[0])
            return multi_out(it, vals)
        return f

    def b_select(it, a):
        need("select", a, 2)
        f = pc_of("select", a[0])
        o = nv("select", a[2:], ["OutputSize"])
        out_size = text("select", o["OutputSize"], "OutputSize",
                        ["full", "compact"]) \
            if "OutputSize" in o else "compact"
        n = flat_of(f).shape[0]
        raw = a[1]
        if isinstance(raw, np.ndarray) and raw.dtype == bool:
            mask = raw.ravel(order="F")
            if mask.size != n:
                err("select", "نقاب منطقی به شمار نقطه‌هاست")
            idx = np.flatnonzero(mask)
        else:
            idxf = mat("select", raw, "indices").ravel()
            if np.any(idxf != np.round(idxf)) or \
                    np.any(idxf < 1) or np.any(idxf > n):
                err("select", "indices در [1,Count] صحیح‌اند")
            idx = idxf.astype(int) - 1
        return subset(f, idx, full=(out_size == "full"))

    def b_remove_invalid(it, a):
        need("removeInvalidPoints", a, 1, 1)
        f = pc_of("removeInvalidPoints", a[0])
        loc = flat_of(f)
        keep = np.flatnonzero(np.all(np.isfinite(loc), axis=1))
        return multi_out(it, [subset(f, keep),
                              (keep + 1).reshape(-1, 1)
                              .astype(float)])

    def b_roi(it, a):
        need("findPointsInROI", a, 2, 2)
        loc = loc_of("findPointsInROI", a[0])
        roi = mat("findPointsInROI", a[1], "roi").ravel()
        if roi.size != 6 or np.any(roi[0::2] > roi[1::2]):
            err("findPointsInROI",
                "roi برابر [xmin xmax ymin ymax zmin zmax] است")
        m = np.all((loc >= roi[0::2]) & (loc <= roi[1::2]), axis=1)
        return (np.flatnonzero(m) + 1).reshape(-1, 1).astype(float)

    # ---------- lidarParameters / pcorganize ----------
    SENSORS = {  # name: (verticalResolution, verticalFoV [up down])
        "OS1Gen1-128": (128, [16.6, -16.6]),
        "OS1Gen1-64": (64, [16.6, -16.6]),
        "OS1Gen1-32": (32, [16.6, -16.6]),
        "HDL64E": (64, [2.0, -24.9]),
        "HDL32E": (32, [10.67, -30.67]),
        "VLP16": (16, [15.0, -15.0]),
    }

    def make_params(vres, vfov, vangles, hres, o):
        hfov = scalar("lidarParameters", o["HorizontalFoV"],
                      "HorizontalFoV", positive=True) \
            if "HorizontalFoV" in o else 360.0
        if hfov > 360:
            err("lidarParameters", "HorizontalFoV حداکثر 360 است")
        sweep = scalar("lidarParameters", o["SweepStartAngle"],
                       "SweepStartAngle", nonnegative=True) \
            if "SweepStartAngle" in o else 0.0
        if sweep >= 360:
            err("lidarParameters", "SweepStartAngle کمتر از 360 است")
        cw = scalar("lidarParameters", o["RotateClockwise"],
                    "RotateClockwise") \
            if "RotateClockwise" in o else 1.0
        hang = hfov / hres
        return struct_of({
            "HorizontalResolution": np.array([[float(hres)]]),
            "VerticalResolution": np.array([[float(vres)]]),
            "VerticalFoV": np.array([vfov], dtype=float),
            "VerticalBeamAngles":
                np.asarray(vangles, dtype=float).reshape(1, -1),
            "HorizontalFoV": np.array([[hfov]]),
            "HorizontalAngResolution": np.array([[hang]]),
            "HorizontalBeamAngles":
                (np.arange(hres) * hang).reshape(1, -1),
            "SweepStartAngle": np.array([[sweep]]),
            "RotateClockwise": np.array([[bool(cw)]]),
            "LidarParamsClass": "lidarParameters"})

    def b_lidar_params(it, a):
        need("lidarParameters", a, 2)
        # split trailing name-value pairs
        pos, rest = [], list(a)
        while len(rest) >= 2 and text_of(rest[-2]) is not None and \
                text_of(rest[-2]).strip().lower() in (
                    "horizontalfov", "sweepstartangle",
                    "rotateclockwise"):
            pos = rest[-2:] + pos
            rest = rest[:-2]
        o = nv("lidarParameters", pos,
               ["HorizontalFoV", "SweepStartAngle",
                "RotateClockwise"])
        if text_of(rest[0]) is not None:
            name = text("lidarParameters", rest[0], "sensorName")
            if len(rest) != 2:
                err("lidarParameters",
                    "lidarParameters(sensorName,horizontalResolution)")
            if name not in SENSORS:
                err("lidarParameters",
                    "حسگر پشتیبانی‌شده: " + " و ".join(SENSORS))
            vres, vfov = SENSORS[name]
            vangles = np.linspace(vfov[0], vfov[1], vres)
            hres = int(scalar("lidarParameters", rest[1],
                              "horizontalResolution", positive=True))
            return make_params(vres, vfov, vangles, hres, o)
        if len(rest) == 3:
            vres = int(scalar("lidarParameters", rest[0],
                              "verticalResolution", positive=True))
            vfov = mat("lidarParameters", rest[1],
                       "verticalFoV").ravel()
            if vfov.size != 2:
                err("lidarParameters", "verticalFoV دو عنصر دارد")
            hres = int(scalar("lidarParameters", rest[2],
                              "horizontalResolution", positive=True))
            vangles = np.linspace(vfov[0], vfov[1], vres)
            return make_params(vres, list(vfov), vangles, hres, o)
        if len(rest) == 2:
            vangles = mat("lidarParameters", rest[0],
                          "verticalBeamAngles").ravel()
            if vangles.size < 1:
                err("lidarParameters", "verticalBeamAngles تهی نیست")
            hres = int(scalar("lidarParameters", rest[1],
                              "horizontalResolution", positive=True))
            return make_params(vangles.size,
                               [float(vangles.max()),
                                float(vangles.min())],
                               vangles, hres, o)
        err("lidarParameters", "صورت ورودی مستند نیست")

    def b_organize(it, a):
        need("pcorganize", a, 2, 2)
        f = pc_of("pcorganize", a[0])
        if not is_struct(a[1]) or \
                fields(a[1]).get("LidarParamsClass") != \
                "lidarParameters":
            err("pcorganize", "params از lidarParameters است")
        p = fields(a[1])
        vangles = np.asarray(p["VerticalBeamAngles"], float).ravel()
        hres = int(np.asarray(p["HorizontalResolution"]).ravel()[0])
        hfov = float(np.asarray(p["HorizontalFoV"]).ravel()[0])
        sweep = float(np.asarray(p["SweepStartAngle"]).ravel()[0])
        cw = bool(np.asarray(p["RotateClockwise"]).ravel()[0])
        loc = flat_of(f)
        fin = np.flatnonzero(np.all(np.isfinite(loc), axis=1))
        pts = loc[fin]
        az = np.degrees(np.arctan2(pts[:, 1], pts[:, 0])) % 360.0
        rel = (sweep - az) % 360.0 if cw else (az - sweep) % 360.0
        col = np.floor(rel / (hfov / hres)).astype(int)
        elev = np.degrees(np.arctan2(
            pts[:, 2], np.hypot(pts[:, 0], pts[:, 1])))
        row = np.argmin(np.abs(elev[:, None] - vangles[None, :]),
                        axis=1)
        m = len(vangles)
        out = np.full((m, hres, 3), np.nan)
        best = {}
        for k in range(len(pts)):
            if col[k] >= hres:
                continue
            key = (row[k], col[k])
            d = abs(elev[k] - vangles[row[k]])
            if key not in best or d < best[key][0]:
                best[key] = (d, fin[k])
        kw = {}
        attrs = {}
        for key, arg in (("Color", "color"), ("Normal", "normal")):
            if key in f:
                attrs[arg] = np.full((m, hres, 3), np.nan)
        if "Intensity" in f:
            attrs["intensity"] = np.full((m, hres), np.nan)
        for (r, c), (_, src) in best.items():
            out[r, c] = loc[src]
            for key, arg in (("Color", "color"),
                             ("Normal", "normal")):
                if key in f:
                    attrs[arg][r, c] = flat_of(f, key)[src]
            if "Intensity" in f:
                attrs["intensity"][r, c] = \
                    flat_of(f, "Intensity").ravel()[src]
        return make_pc(out, **attrs)

    # ---------- tform / transform / merge / cat / align ----------
    def make_tform(R, t, cls):
        A = np.eye(4)
        A[:3, :3] = R
        A[:3, 3] = t
        return struct_of({"Rotation": np.asarray(R, float),
                          "Translation":
                              np.asarray(t, float).reshape(1, 3),
                          "A": A, "TformClass": cls})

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

    def rot_xyz(deg):
        x, y, z = np.radians(np.asarray(deg, float).ravel())
        Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)],
                       [0, math.sin(x), math.cos(x)]])
        Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0],
                       [-math.sin(y), 0, math.cos(y)]])
        Rz = np.array([[math.cos(z), -math.sin(z), 0],
                       [math.sin(z), math.cos(z), 0], [0, 0, 1]])
        return Rz @ Ry @ Rx

    def make_tform_ctor(name, cls):
        def f(it, a):
            need(name, a, 0, 2)
            if len(a) == 0:
                return make_tform(np.eye(3), np.zeros(3), cls)
            if len(a) == 1:
                A = mat(name, a[0], "A")
                if A.shape != (4, 4) or not np.allclose(
                        A[3], [0, 0, 0, 1], atol=1e-9):
                    err(name, "A ماتریس ۴×۴ همگن است")
                R, t = A[:3, :3], A[:3, 3]
            else:
                first = mat(name, a[0], "R")
                t = mat(name, a[1], "t").ravel()
                if t.size != 3:
                    err(name, "translation سه‌تایی است")
                if first.shape == (3, 3):
                    R = first
                elif first.size == 3 and cls == "rigidtform3d":
                    R = rot_xyz(first.ravel())  # rotationAngles deg
                else:
                    err(name, "R سه‌درسه یا زاویه‌های چرخش است")
            if cls == "rigidtform3d" and not np.allclose(
                    R @ R.T, np.eye(3), atol=1e-8):
                err(name, "R چرخش متعامد است")
            return make_tform(R, t, cls)
        return f

    def transform_pc(f, R, t):
        loc = flat_of(f) @ R.T + t
        kw = {}
        if "Normal" in f:
            try:
                N = flat_of(f, "Normal") @ np.linalg.inv(R).T
            except np.linalg.LinAlgError:
                err("pctransform", "tform تکین است")
            nn = np.linalg.norm(N, axis=1, keepdims=True)
            kw["normal"] = np.divide(N, nn, out=np.zeros_like(N),
                                     where=nn > 0)
        if "Color" in f:
            kw["color"] = flat_of(f, "Color")
        if "Intensity" in f:
            kw["intensity"] = flat_of(f, "Intensity")
        shape = org_shape(f)
        if shape is not None:
            m, n = shape
            loc = loc.reshape(n, m, 3).transpose(1, 0, 2)
            for k in ("color", "normal"):
                if k in kw:
                    kw[k] = kw[k].reshape(n, m, 3).transpose(1, 0, 2)
            if "intensity" in kw:
                kw["intensity"] = kw["intensity"].reshape(n, m).T
        return make_pc(loc, **kw)

    def b_transform(it, a):
        need("pctransform", a, 2, 2)
        f = pc_of("pctransform", a[0])
        R, t = tform_of("pctransform", a[1])
        return transform_pc(f, R, t)

    def concat_pcs(name, pcs):
        fs = [fields(p) for p in pcs]
        loc = np.vstack([flat_of(f) for f in fs])
        kw = {}
        for key, arg in (("Color", "color"), ("Normal", "normal"),
                         ("Intensity", "intensity")):
            if all(key in f for f in fs):
                kw[arg] = np.vstack([flat_of(f, key) for f in fs])
        return make_pc(loc, **kw)

    def b_merge(it, a):
        need("pcmerge", a, 3, 3)
        pcs = [a[0], a[1]]
        for p in pcs:
            pc_of("pcmerge", p)
        step = scalar("pcmerge", a[2], "gridStep", nonnegative=True)
        if step == 0:
            return concat_pcs("pcmerge", pcs)
        loc = np.vstack([flat_of(fields(p)) for p in pcs])
        fin = np.all(np.isfinite(loc), axis=1)
        return make_pc(grid_average(loc[fin], step))

    def b_cat(it, a):
        need("pccat", a, 1, 1)
        pcs = pc_list("pccat", a[0])
        shapes = [org_shape(fields(p)) for p in pcs]
        if all(s is not None for s in shapes) and \
                len({s[0] for s in shapes}) == 1:
            loc = np.concatenate(
                [np.asarray(fields(p)["Location"], float)
                 for p in pcs], axis=1)
            kw = {}
            for key, arg in (("Color", "color"),
                             ("Normal", "normal")):
                if all(key in fields(p) for p in pcs):
                    kw[arg] = np.concatenate(
                        [np.asarray(fields(p)[key], float)
                         for p in pcs], axis=1)
            if all("Intensity" in fields(p) for p in pcs):
                kw["intensity"] = np.concatenate(
                    [np.asarray(fields(p)["Intensity"], float)
                     for p in pcs], axis=1)
            return make_pc(loc, **kw)
        return concat_pcs("pccat", pcs)

    def tform_list(name, v):
        if is_struct(v) and "Rotation" in fields(v):
            return [tform_of(name, v)]
        if isinstance(v, StructArray):
            return [tform_of(name, StructArray(list(v.fields),
                                               [[d]]))
                    for d in v.flat_column_major()]
        if isinstance(v, CellArray):
            flat = v._nd_flat if v._nd_flat is not None else \
                [c for row in v.data for c in row]
            return [tform_of(name, c) for c in flat]
        err(name, "آرایهٔ tform می‌خواهد")

    def b_align(it, a):
        need("pcalign", a, 2)
        pcs = pc_list("pcalign", a[0])
        tfs = tform_list("pcalign", a[1])
        if len(pcs) != len(tfs):
            err("pcalign", "شمار ابر و tform برابر است")
        rest = list(a[2:])
        step = None
        if rest and text_of(rest[0]) is None:
            step = scalar("pcalign", rest[0], "gridStep",
                          positive=True)
            rest = rest[1:]
        o = nv("pcalign", rest, ["GridFilter"])
        if "GridFilter" in o:
            text("pcalign", o["GridFilter"], "GridFilter",
                 ["gridAverage", "nonuniformGridSample", "random",
                  "none"])
        moved = [transform_pc(fields(p), R, t)
                 for p, (R, t) in zip(pcs, tfs)]
        out = concat_pcs("pcalign", moved)
        if step is not None:
            loc = flat_of(fields(out))
            fin = np.all(np.isfinite(loc), axis=1)
            out = make_pc(grid_average(loc[fin], step))
        return out

    # ---------- pcmedian / pcbin ----------
    def b_median(it, a):
        need("pcmedian", a, 1)
        f = pc_of("pcmedian", a[0])
        o = nv("pcmedian", a[1:],
               ["Dimensions", "FilterSize", "Radius"])
        dims = [1, 2, 3]
        if "Dimensions" in o:
            dv = mat("pcmedian", o["Dimensions"],
                     "Dimensions").ravel()
            if dv.size == 0 or np.any(dv != np.round(dv)) or \
                    np.any(dv < 1) or np.any(dv > 3) or \
                    list(dv) != sorted(set(dv)):
                err("pcmedian",
                    "Dimensions زیرمجموعهٔ صعودی [1 2 3] است")
            dims = [int(x) for x in dv]
        shape = org_shape(f)
        if shape is not None:
            m, n = shape
            if m < 3 or n < 3:
                err("pcmedian", "ابر سازمان‌یافته دست‌کم 3×3 است")
            if "FilterSize" in o:
                fs = int(scalar("pcmedian", o["FilterSize"],
                                "FilterSize", positive=True))
                if fs % 2 == 0 or fs < 3 or fs > min(m, n):
                    err("pcmedian",
                        "FilterSize فرد در [3,min(M,N)] است")
            else:
                fs = 5
                while fs > min(m, n):
                    fs -= 2
            loc = np.asarray(f["Location"], float).copy()
            r = fs // 2
            src = np.asarray(f["Location"], float)
            for i in range(m):
                for j in range(n):
                    win = src[max(0, i - r):i + r + 1,
                              max(0, j - r):j + r + 1, :]
                    for d in dims:
                        vals = win[:, :, d - 1].ravel()
                        vals = vals[np.isfinite(vals)]
                        if vals.size:
                            loc[i, j, d - 1] = np.median(vals)
            kw = {arg: f[key] for key, arg in
                  (("Color", "color"), ("Normal", "normal"),
                   ("Intensity", "intensity")) if key in f}
            return make_pc(loc, **kw)
        loc = flat_of(f).copy()
        fin = np.all(np.isfinite(loc), axis=1)
        if "Radius" in o:
            radius = scalar("pcmedian", o["Radius"], "Radius",
                            positive=True)
        else:
            pts = loc[fin]
            if len(pts) < 2:
                radius = 1.0
            else:
                D = np.sqrt(np.sum(
                    (pts[:, None, :] - pts[None, :, :]) ** 2, axis=2))
                np.fill_diagonal(D, np.inf)
                radius = 2.0 * float(np.median(D.min(axis=1)))
                if radius <= 0:
                    radius = 1.0
        pts = loc[fin]
        D = np.sqrt(np.sum((loc[:, None, :] - pts[None, :, :]) ** 2,
                           axis=2)) if len(pts) else \
            np.zeros((len(loc), 0))
        for i in range(len(loc)):
            if not fin[i]:
                continue
            nb = pts[D[i] <= radius]
            if len(nb):
                for d in dims:
                    loc[i, d - 1] = np.median(nb[:, d - 1])
        kw = {}
        for key, arg in (("Color", "color"), ("Normal", "normal"),
                         ("Intensity", "intensity")):
            if key in f:
                kw[arg] = flat_of(f, key)
        return make_pc(loc, **kw)

    def b_bin(it, a):
        need("pcbin", a, 2, 3)
        f = pc_of("pcbin", a[0])
        gs = mat("pcbin", a[1], "gridSize").ravel()
        if gs.size != 3 or np.any(gs != np.round(gs)) or \
                np.any(gs < 1):
            err("pcbin", "gridSize سه‌تایی صحیح مثبت است")
        gs = [int(x) for x in gs]
        loc = flat_of(f)
        if len(a) == 3:
            roi = mat("pcbin", a[2], "roi").ravel()
            if roi.size != 6 or np.any(roi[0::2] > roi[1::2]):
                err("pcbin", "roi شش‌تایی [xmin xmax ...] است")
            lo, hi = roi[0::2], roi[1::2]
        else:
            fin = loc[np.all(np.isfinite(loc), axis=1)]
            if len(fin) == 0:
                err("pcbin", "نقطهٔ متناهی نیست")
            lo, hi = fin.min(axis=0), fin.max(axis=0)
        span = np.where(hi > lo, hi - lo, 1.0)
        cells = [np.zeros((0, 1)) for _ in range(int(np.prod(gs)))]
        for i, p in enumerate(loc):
            if not np.all(np.isfinite(p)):
                continue
            if np.any(p < lo) or np.any(p > hi):
                continue
            ijk = np.minimum(
                ((p - lo) / span * np.array(gs)).astype(int),
                np.array(gs) - 1)
            lin = ijk[0] + gs[0] * (ijk[1] + gs[1] * ijk[2])
            cells[lin] = np.vstack([cells[lin], [[i + 1.0]]])
        rows = [[cells[i + gs[0] * j] for j in range(gs[1])]
                for i in range(gs[0])]
        return CellArray(rows, nd_shape=tuple(gs), nd_flat=cells)

    # ---------- lidarScan / pc2scan ----------
    def make_scan(ranges, angles):
        ranges = np.asarray(ranges, float).ravel()
        angles = np.asarray(angles, float).ravel()
        cart = np.c_[ranges * np.cos(angles),
                     ranges * np.sin(angles)]
        return struct_of({
            "Ranges": ranges.reshape(-1, 1),
            "Angles": angles.reshape(-1, 1),
            "Cartesian": cart,
            "Count": np.array([[float(len(ranges))]]),
            "LidarScanClass": "lidarScan"})

    def b_lidar_scan(it, a):
        need("lidarScan", a, 1, 2)
        if len(a) == 2:
            ranges = mat("lidarScan", a[0], "ranges",
                         finite=False).ravel()
            angles = mat("lidarScan", a[1], "angles",
                         finite=False).ravel()
            if ranges.size != angles.size:
                err("lidarScan", "ranges و angles هم‌طول‌اند")
            return make_scan(ranges, angles)
        cart = mat("lidarScan", a[0], "cart", finite=False)
        if cart.shape[1] != 2:
            err("lidarScan", "cart باید n×2 باشد")
        return make_scan(np.hypot(cart[:, 0], cart[:, 1]),
                         np.arctan2(cart[:, 1], cart[:, 0]))

    def b_pc2scan(it, a):
        need("pc2scan", a, 1)
        f = pc_of("pc2scan", a[0])
        rest = list(a[1:])
        R, t = np.eye(3), np.zeros(3)
        if rest and text_of(rest[0]) is None:
            R, t = tform_of("pc2scan", rest[0])
            rest = rest[1:]
        o = nv("pc2scan", rest,
               ["ElevationAngleTolerance", "ScanAngleResolution",
                "ScanRangeLimits", "ScanAngleLimits"])
        etol = scalar("pc2scan", o["ElevationAngleTolerance"],
                      "ElevationAngleTolerance", positive=True) \
            if "ElevationAngleTolerance" in o else 1.0
        res = scalar("pc2scan", o["ScanAngleResolution"],
                     "ScanAngleResolution", positive=True) \
            if "ScanAngleResolution" in o else 0.5
        rlim = mat("pc2scan", o["ScanRangeLimits"],
                   "ScanRangeLimits").ravel() \
            if "ScanRangeLimits" in o else \
            np.array([np.finfo(float).eps, 80.0])
        alim = mat("pc2scan", o["ScanAngleLimits"],
                   "ScanAngleLimits").ravel() \
            if "ScanAngleLimits" in o else np.array([-90.0, 90.0])
        if rlim.size != 2 or alim.size != 2 or \
                rlim[0] < 0 or rlim[1] <= rlim[0] or \
                alim[1] <= alim[0]:
            err("pc2scan", "بازه‌های اسکن نامعتبر است")
        pts = (flat_of(f) - t) @ R  # into sensor frame: R'(p-t)
        pts = pts[np.all(np.isfinite(pts), axis=1)]
        rng_xy = np.hypot(pts[:, 0], pts[:, 1])
        elev = np.degrees(np.arctan2(pts[:, 2], rng_xy))
        az = np.degrees(np.arctan2(pts[:, 1], pts[:, 0]))
        keep = (np.abs(elev) <= etol) & (rng_xy >= rlim[0]) & \
            (rng_xy <= rlim[1]) & (az >= alim[0]) & (az <= alim[1])
        az, rng_xy = az[keep], rng_xy[keep]
        nbins = max(1, int(round((alim[1] - alim[0]) / res)))
        centers = alim[0] + (np.arange(nbins) + 0.5) * \
            (alim[1] - alim[0]) / nbins
        ranges = np.full(nbins, np.inf)
        if len(az):
            bidx = np.minimum(
                ((az - alim[0]) / (alim[1] - alim[0]) * nbins)
                .astype(int), nbins - 1)
            for b, r in zip(bidx, rng_xy):
                ranges[b] = min(ranges[b], r)
        return make_scan(ranges, np.radians(centers))

    # ---------- pcfitcuboid / segmentGroundFromLidarData ----------
    def b_fitcuboid(it, a):
        need("pcfitcuboid", a, 1, 2)
        loc = loc_of("pcfitcuboid", a[0])
        loc = loc[np.all(np.isfinite(loc), axis=1)]
        if len(a) == 2:
            idx = mat("pcfitcuboid", a[1], "indices").ravel()
            if np.any(idx != np.round(idx)) or np.any(idx < 1) or \
                    np.any(idx > len(loc)):
                err("pcfitcuboid", "indices در بازهٔ نقطه‌هاست")
            loc = loc[idx.astype(int) - 1]
        if len(loc) < 4:
            err("pcfitcuboid", "دست‌کم چهار نقطه می‌خواهد")
        xy = loc[:, :2]
        best = None
        for deg in np.arange(0.0, 180.0, 0.5):
            th = math.radians(deg)
            rot = np.array([[math.cos(th), math.sin(th)],
                            [-math.sin(th), math.cos(th)]])
            q = xy @ rot.T
            ext = q.max(axis=0) - q.min(axis=0)
            area = ext[0] * ext[1]
            if best is None or area < best[0]:
                best = (area, deg)
        deg = best[1]
        for step in (0.1, 0.01, 0.001):
            cand = [deg + k * step for k in (-5, -2, -1, 0, 1, 2, 5)]
            for cd in cand:
                th = math.radians(cd)
                rot = np.array([[math.cos(th), math.sin(th)],
                                [-math.sin(th), math.cos(th)]])
                q = xy @ rot.T
                ext = q.max(axis=0) - q.min(axis=0)
                if ext[0] * ext[1] < best[0]:
                    best = (ext[0] * ext[1], cd)
            deg = best[1]
        th = math.radians(deg)
        rot = np.array([[math.cos(th), math.sin(th)],
                        [-math.sin(th), math.cos(th)]])
        q = xy @ rot.T
        qmin, qmax = q.min(axis=0), q.max(axis=0)
        center_xy = rot.T @ ((qmin + qmax) / 2)
        dims = np.array([qmax[0] - qmin[0], qmax[1] - qmin[1],
                         loc[:, 2].max() - loc[:, 2].min()])
        center = np.array([center_xy[0], center_xy[1],
                           (loc[:, 2].max() + loc[:, 2].min()) / 2])
        zrot = deg % 180.0
        if zrot > 90.0:
            zrot -= 180.0
        params = np.array([[center[0], center[1], center[2],
                            dims[0], dims[1], dims[2],
                            0.0, 0.0, zrot]])
        return struct_of({
            "Parameters": params,
            "Center": center.reshape(1, 3),
            "Dimensions": dims.reshape(1, 3),
            "Orientation": np.array([[0.0, 0.0, zrot]]),
            "ModelClass": "cuboidModel"})

    def b_segment_ground(it, a):
        need("segmentGroundFromLidarData", a, 1)
        name = "segmentGroundFromLidarData"
        f = pc_of(name, a[0])
        o = nv(name, a[1:], ["ElevationAngleDelta"])
        delta = scalar(name, o["ElevationAngleDelta"],
                       "ElevationAngleDelta", positive=True) \
            if "ElevationAngleDelta" in o else 10.0
        shape = org_shape(f)
        loc = flat_of(f)
        fin = np.all(np.isfinite(loc), axis=1)
        elev = np.degrees(np.arctan2(
            loc[:, 2], np.hypot(loc[:, 0], loc[:, 1])))
        ground = np.zeros(len(loc), dtype=bool)
        if not np.any(fin):
            err(name, "نقطهٔ متناهی نیست")
        seed_elev = np.min(elev[fin])
        seeds = np.flatnonzero(fin & (elev <= seed_elev + delta))
        if shape is not None:
            m, n = shape
            grid = np.arange(m * n).reshape(n, m).T  # [i,j] flat
            seen = np.zeros(len(loc), dtype=bool)
            stack = list(seeds)
            seen[stack] = True
            while stack:
                cur = stack.pop()
                ground[cur] = True
                i, j = cur % m, cur // m
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < m and 0 <= jj < n:
                        nb = grid[ii, jj]
                        if fin[nb] and not seen[nb] and \
                                abs(elev[nb] - elev[cur]) <= delta:
                            seen[nb] = True
                            stack.append(nb)
            return ground.reshape(n, m).T
        pts = loc[fin]
        D = np.sqrt(np.sum((pts[:, None, :] - pts[None, :, :]) ** 2,
                           axis=2))
        k = min(8, len(pts) - 1)
        nbrs = np.argsort(D, axis=1)[:, 1:k + 1] if k else \
            np.zeros((len(pts), 0), dtype=int)
        fin_idx = np.flatnonzero(fin)
        pos = {int(v): i for i, v in enumerate(fin_idx)}
        seen = np.zeros(len(pts), dtype=bool)
        stack = [pos[int(s)] for s in seeds if int(s) in pos]
        for s in stack:
            seen[s] = True
        while stack:
            cur = stack.pop()
            ground[fin_idx[cur]] = True
            for nb in nbrs[cur]:
                if not seen[nb] and abs(
                        elev[fin_idx[nb]]
                        - elev[fin_idx[cur]]) <= delta:
                    seen[nb] = True
                    stack.append(int(nb))
        return ground.reshape(-1, 1)

    # ---------- registration: ICP / NDT / CPD ----------
    def kabsch(src, dst, w=None):
        if w is None:
            w = np.ones(len(src))
        w = w / w.sum()
        cs = w @ src
        cd = w @ dst
        H = (src - cs).T @ (w[:, None] * (dst - cd))
        U, _, Vt = np.linalg.svd(H)
        R = Vt.T @ U.T
        if np.linalg.det(R) < 0:
            Vt[-1] *= -1
            R = Vt.T @ U.T
        return R, cd - R @ cs

    def nearest(src, dst):
        D = np.sqrt(np.sum((src[:, None, :] - dst[None, :, :]) ** 2,
                           axis=2))
        idx = np.argmin(D, axis=1)
        return idx, D[np.arange(len(src)), idx]

    def rmse_of(moved, fixed):
        _, d = nearest(fixed, moved)
        return float(np.sqrt(np.mean(d ** 2))) if len(d) else \
            float("nan")

    def reg_out(it, moving_f, R, t, fixed_loc):
        moved = transform_pc(moving_f, R, t)
        return multi_out(it, [make_tform(R, t, "rigidtform3d"),
                              moved,
                              np.array([[rmse_of(
                                  flat_of(fields(moved)),
                                  fixed_loc)]])])

    def normals_of(loc, k=6):
        k = max(3, min(k, len(loc)))
        D = np.sqrt(np.sum((loc[:, None, :] - loc[None, :, :]) ** 2,
                           axis=2))
        idx = np.argsort(D, axis=1)[:, :k]
        out = np.zeros_like(loc)
        for i in range(len(loc)):
            c = loc[idx[i]] - loc[idx[i]].mean(axis=0)
            _, _, vt = np.linalg.svd(c, full_matrices=False)
            out[i] = vt[-1]
        return out

    def b_register_icp(it, a):
        need("pcregistericp", a, 2)
        mf = pc_of("pcregistericp", a[0])
        ff = pc_of("pcregistericp", a[1])
        o = nv("pcregistericp", a[2:],
               ["Metric", "InlierRatio", "MaxIterations",
                "Tolerance", "InitialTransform", "Extrapolate"])
        metric = text("pcregistericp", o["Metric"], "Metric",
                      ["pointToPoint", "pointToPlane",
                       "planeToPlane"]) if "Metric" in o \
            else "pointToPlane"
        inlier = scalar("pcregistericp", o["InlierRatio"],
                        "InlierRatio", positive=True) \
            if "InlierRatio" in o else 1.0
        if inlier > 1:
            err("pcregistericp", "InlierRatio در (0,1] است")
        maxit = int(scalar("pcregistericp", o["MaxIterations"],
                           "MaxIterations", positive=True)) \
            if "MaxIterations" in o else 20
        tol = mat("pcregistericp", o["Tolerance"],
                  "Tolerance").ravel() if "Tolerance" in o else \
            np.array([0.01, 0.009])
        if tol.size != 2 or np.any(tol < 0):
            err("pcregistericp", "Tolerance دوتایی نامنفی است")
        if "Extrapolate" in o:
            scalar("pcregistericp", o["Extrapolate"], "Extrapolate")
        src = flat_of(mf)
        dst = flat_of(ff)
        src = src[np.all(np.isfinite(src), axis=1)]
        dst = dst[np.all(np.isfinite(dst), axis=1)]
        if len(src) < 3 or len(dst) < 3:
            err("pcregistericp", "دست‌کم سه نقطه در هر ابر")
        if "InitialTransform" in o:
            R, t = tform_of("pcregistericp", o["InitialTransform"])
        else:
            R, t = np.eye(3), dst.mean(axis=0) - src.mean(axis=0)
        dst_n = normals_of(dst) if metric != "pointToPoint" else None
        for _ in range(maxit):
            moved = src @ R.T + t
            idx, dist = nearest(moved, dst)
            keep = dist <= np.quantile(dist, inlier) \
                if inlier < 1 else np.ones(len(src), dtype=bool)
            if keep.sum() < 3:
                break
            if metric == "pointToPoint":
                dR, dt = kabsch(moved[keep], dst[idx[keep]])
            else:
                # point-to-plane linearized step on (omega, dt)
                p = moved[keep]
                q = dst[idx[keep]]
                nn = dst_n[idx[keep]]
                A = np.hstack([np.cross(p, nn), nn])
                b = np.sum(nn * (q - p), axis=1)
                sol, *_ = np.linalg.lstsq(A, b, rcond=None)
                w = sol[:3]
                ang = np.linalg.norm(w)
                if ang < 1e-14:
                    dR = np.eye(3)
                else:
                    kax = w / ang
                    K = np.array([[0, -kax[2], kax[1]],
                                  [kax[2], 0, -kax[0]],
                                  [-kax[1], kax[0], 0]])
                    dR = np.eye(3) + math.sin(ang) * K + \
                        (1 - math.cos(ang)) * (K @ K)
                dt = sol[3:]
            R_new, t_new = dR @ R, dR @ t + dt
            d_ang = math.degrees(math.acos(max(-1.0, min(1.0,
                (np.trace(dR) - 1) / 2))))
            R, t = R_new, t_new
            if np.linalg.norm(dt) <= tol[0] and d_ang <= tol[1]:
                break
        return reg_out(it, mf, R, t, dst)

    def b_register_ndt(it, a):
        need("pcregisterndt", a, 3)
        mf = pc_of("pcregisterndt", a[0])
        ff = pc_of("pcregisterndt", a[1])
        step = scalar("pcregisterndt", a[2], "gridStep",
                      positive=True)
        o = nv("pcregisterndt", a[3:],
               ["InitialTransform", "OutlierRatio",
                "MaxIterations", "Tolerance"])
        outlier = scalar("pcregisterndt", o["OutlierRatio"],
                         "OutlierRatio", nonnegative=True) \
            if "OutlierRatio" in o else 0.55
        if outlier >= 1:
            err("pcregisterndt", "OutlierRatio در [0,1) است")
        maxit = int(scalar("pcregisterndt", o["MaxIterations"],
                           "MaxIterations", positive=True)) \
            if "MaxIterations" in o else 30
        tol = mat("pcregisterndt", o["Tolerance"],
                  "Tolerance").ravel() if "Tolerance" in o else \
            np.array([0.01, 0.009])
        if tol.size != 2 or np.any(tol < 0):
            err("pcregisterndt", "Tolerance دوتایی نامنفی است")
        src = flat_of(mf)
        dst = flat_of(ff)
        src = src[np.all(np.isfinite(src), axis=1)]
        dst = dst[np.all(np.isfinite(dst), axis=1)]
        if len(src) < 3 or len(dst) < 4:
            err("pcregisterndt", "نقطهٔ کافی نیست")
        # voxel Gaussians of the fixed cloud
        keys = np.floor(dst / step).astype(np.int64)
        cells = {}
        for k, p in zip(map(tuple, keys), dst):
            cells.setdefault(k, []).append(p)
        gauss = {}
        for k, pts in cells.items():
            pts = np.array(pts)
            if len(pts) < 4:
                continue
            mu = pts.mean(axis=0)
            cov = np.cov(pts.T) + 1e-6 * np.eye(3)
            gauss[k] = (mu, np.linalg.inv(cov))
        if not gauss:
            err("pcregisterndt",
                "gridStep کوچک است؛ وکسل چهارنقطه‌ای نیست")
        if "InitialTransform" in o:
            R0, t0 = tform_of("pcregisterndt",
                              o["InitialTransform"])
        else:
            R0 = np.eye(3)
            t0 = dst.mean(axis=0) - src.mean(axis=0)

        def unpack(x):
            w = x[:3]
            ang = np.linalg.norm(w)
            if ang < 1e-14:
                dR = np.eye(3)
            else:
                kax = w / ang
                K = np.array([[0, -kax[2], kax[1]],
                              [kax[2], 0, -kax[0]],
                              [-kax[1], kax[0], 0]])
                dR = np.eye(3) + math.sin(ang) * K + \
                    (1 - math.cos(ang)) * (K @ K)
            return dR @ R0, dR @ t0 + x[3:]

        def score(x):
            R, t = unpack(x)
            moved = src @ R.T + t
            mk = np.floor(moved / step).astype(np.int64)
            total = 0.0
            for k, p in zip(map(tuple, mk), moved):
                g = gauss.get(k)
                if g is None:
                    total += outlier
                    continue
                d = p - g[0]
                total += (1 - outlier) * math.exp(
                    -0.5 * float(d @ g[1] @ d)) + outlier
            return -total
        x = np.zeros(6)
        for _ in range(maxit):
            f0 = score(x)
            grad = np.zeros(6)
            h = 1e-6
            for j in range(6):
                xp = x.copy()
                xp[j] += h
                grad[j] = (score(xp) - f0) / h
            step_vec = -grad
            alpha = 1.0
            improved = False
            for _ls in range(30):
                xn = x + alpha * step_vec
                if score(xn) < f0:
                    improved = True
                    break
                alpha /= 2
            if not improved:
                break
            dx = xn - x
            x = xn
            if np.linalg.norm(dx[3:]) <= tol[0] and \
                    math.degrees(np.linalg.norm(dx[:3])) <= tol[1]:
                break
        R, t = unpack(x)
        return reg_out(it, mf, R, t, dst)

    def b_register_cpd(it, a):
        need("pcregistercpd", a, 2)
        mf = pc_of("pcregistercpd", a[0])
        ff = pc_of("pcregistercpd", a[1])
        o = nv("pcregistercpd", a[2:],
               ["Transform", "OutlierRatio", "MaxIterations",
                "Tolerance", "InteractionSigma"])
        mode = text("pcregistercpd", o["Transform"], "Transform",
                    ["Rigid", "Affine", "Nonrigid"]) \
            if "Transform" in o else "Rigid"
        outlier = scalar("pcregistercpd", o["OutlierRatio"],
                         "OutlierRatio", nonnegative=True) \
            if "OutlierRatio" in o else 0.1
        if outlier >= 1:
            err("pcregistercpd", "OutlierRatio در [0,1) است")
        maxit = int(scalar("pcregistercpd", o["MaxIterations"],
                           "MaxIterations", positive=True)) \
            if "MaxIterations" in o else 50
        tol = scalar("pcregistercpd", o["Tolerance"], "Tolerance",
                     nonnegative=True) if "Tolerance" in o else 1e-5
        if "InteractionSigma" in o:
            scalar("pcregistercpd", o["InteractionSigma"],
                   "InteractionSigma", positive=True)
        src = flat_of(mf)
        dst = flat_of(ff)
        src = src[np.all(np.isfinite(src), axis=1)]
        dst = dst[np.all(np.isfinite(dst), axis=1)]
        if len(src) < 3 or len(dst) < 3:
            err("pcregistercpd", "دست‌کم سه نقطه در هر ابر")
        # CPD EM: moving points are GMM centroids, fixed are data
        Y = src.copy()
        X = dst
        m, n = len(Y), len(X)
        sigma2 = float(np.mean(np.sum(
            (X[:, None, :] - Y[None, :, :]) ** 2, axis=2))) / 3.0
        sigma2 = max(sigma2, 1e-12)
        B = np.eye(3)
        t = np.zeros(3)
        prev = None
        for _ in range(maxit):
            T = Y @ B.T + t
            D2 = np.sum((X[:, None, :] - T[None, :, :]) ** 2, axis=2)
            P = np.exp(-D2 / (2 * sigma2))
            denom = P.sum(axis=1) + (outlier / max(1 - outlier, 1e-9)) \
                * (m / n) * (2 * math.pi * sigma2) ** 1.5
            P = P / np.maximum(denom, 1e-300)[:, None]
            Np = P.sum()
            if Np < 1e-9:
                break
            mu_x = (P.sum(axis=0) @ Y) / Np
            mu_y = (P.sum(axis=1) @ X) / Np
            Yc = Y - mu_x
            Xc = X - mu_y
            A = Yc.T @ (P.T @ Xc)
            if mode == "Rigid":
                U, s, Vt = np.linalg.svd(A)
                d = np.sign(np.linalg.det(Vt.T @ U.T)) or 1.0
                Dd = np.diag([1, 1, d])
                R = Vt.T @ Dd @ U.T
                B = R  # rigid: rotation only, no scale
            else:
                G = Yc.T @ (P.sum(axis=0)[:, None] * Yc)
                B = np.linalg.solve(
                    G + 1e-9 * np.eye(3), A).T
            t = mu_y - B @ mu_x
            T = Y @ B.T + t
            resid = float(np.sum(P * np.sum(
                (X[:, None, :] - T[None, :, :]) ** 2, axis=2)))
            sigma2 = max(resid / (3 * Np), 1e-12)
            if prev is not None and abs(prev - sigma2) <= \
                    tol * max(prev, 1e-12):
                break
            prev = sigma2
        # B is row-convention (Y @ B.T + t); tform is column
        if mode == "Rigid":
            U, _, Vt = np.linalg.svd(B)
            R = Vt.T @ U.T
            if np.linalg.det(R) < 0:
                Vt[-1] *= -1
                R = Vt.T @ U.T
            return reg_out(it, mf, R.T, t, dst)
        moved = transform_pc(mf, B.T, t)
        cls = "affinetform3d" if mode == "Affine" else \
            "displacementField"
        tform = make_tform(B.T, t, cls) if mode == "Affine" else \
            struct_of({"Displacement":
                       (flat_of(fields(moved)) - src),
                       "TformClass": cls})
        return multi_out(it, [tform, moved, np.array(
            [[rmse_of(flat_of(fields(moved)), dst)]])])

    # ---------- pcshow (house ASCII graphics) ----------
    def b_pcshow(it, a):
        need("pcshow", a, 1)
        rest = list(a[1:])
        color = None
        if is_pc(a[0]):
            loc = flat_of(fields(a[0]))
        elif text_of(a[0]) is not None:
            loc = flat_of(fields(b_pcread(it, [a[0]])))
        else:
            loc = mat("pcshow", a[0], "xyzPoints", finite=False,
                      nd=True)
            if loc.ndim == 3:
                loc = loc.transpose(1, 0, 2).reshape(-1, 3)
            elif loc.shape[1] != 3:
                err("pcshow", "xyzPoints باید M×3 یا M×N×3 باشد")
        if rest and text_of(rest[0]) is None:
            color = mat("pcshow", rest[0], "color", finite=False,
                        nd=True)
            rest = rest[1:]
        o = nv("pcshow", rest,
               ["MarkerSize", "BackgroundColor", "VerticalAxis",
                "VerticalAxisDir", "ColorSource",
                "AxesVisibility", "Parent"])
        if "MarkerSize" in o:
            scalar("pcshow", o["MarkerSize"], "MarkerSize",
                   positive=True)
        vaxis = text("pcshow", o["VerticalAxis"], "VerticalAxis",
                     ["X", "Y", "Z"]) if "VerticalAxis" in o else "Z"
        if "VerticalAxisDir" in o:
            text("pcshow", o["VerticalAxisDir"], "VerticalAxisDir",
                 ["Up", "Down"])
        if "ColorSource" in o:
            text("pcshow", o["ColorSource"], "ColorSource",
                 ["auto", "X", "Y", "Z", "Intensity", "Color",
                  "Row", "Column"])
        if "AxesVisibility" in o:
            text("pcshow", o["AxesVisibility"], "AxesVisibility",
                 ["on", "off"])
        if "BackgroundColor" in o and \
                text_of(o["BackgroundColor"]) is None:
            bg = mat("pcshow", o["BackgroundColor"],
                     "BackgroundColor").ravel()
            if bg.size != 3 or np.any(bg < 0) or np.any(bg > 1):
                err("pcshow", "BackgroundColor سه‌تایی RGB است")
        fin = loc[np.all(np.isfinite(loc), axis=1)]
        if len(fin) == 0:
            err("pcshow", "نقطهٔ متناهی برای نمایش نیست")
        axes_pair = {"Z": (0, 1), "Y": (0, 2), "X": (1, 2)}[vaxis]
        ORIG["plot"](it, [fin[:, axes_pair[0]].reshape(-1, 1),
                          fin[:, axes_pair[1]].reshape(-1, 1), "o"])
        return ORIG["gca"](it, [])

    # ---------- blockedPointCloud ----------
    def b_blocked(it, a):
        need("blockedPointCloud", a, 2)
        if is_pc(a[0]):
            pc = a[0]
            source = pc
        elif text_of(a[0]) is not None:
            pc = b_pcread(it, [a[0]])
            source = text("blockedPointCloud", a[0], "source")
        else:
            err("blockedPointCloud",
                "source ابر یا نام فایل PLY/PCD است")
        o = nv("blockedPointCloud", a[2:],
               ["Adapter", "AlternateFileSystemRoots"])
        if "Adapter" in o:
            err("blockedPointCloud",
                "Adapter خانه InMemory است و ساخته نمی‌شود")
        bs = mat("blockedPointCloud", a[1], "blockSize").ravel()
        if bs.size not in (1, 2, 3) or np.any(bs <= 0):
            err("blockedPointCloud",
                "blockSize اسکالر یا دو/سه‌تایی مثبت است")
        f = fields(pc)
        loc = flat_of(f)
        fin = loc[np.all(np.isfinite(loc), axis=1)]
        if len(fin) == 0:
            err("blockedPointCloud", "نقطهٔ متناهی نیست")
        lo, hi = fin.min(axis=0), fin.max(axis=0)
        extent = np.maximum(hi - lo, 0.0)
        block = np.where(extent > 0, extent, 1.0)
        block[:bs.size] = bs
        size_blocks = np.maximum(
            np.ceil(extent / block), 1).astype(int)
        return struct_of({
            "Source": source,
            "BlockSize": block.reshape(1, 3),
            "SizeInBlocks": size_blocks.reshape(1, 3)
                .astype(float),
            "XLimits": np.array([[lo[0], hi[0]]]),
            "YLimits": np.array([[lo[1], hi[1]]]),
            "ZLimits": np.array([[lo[2], hi[2]]]),
            "NumPoints": np.array([[float(len(loc))]]),
            "Adapter": "InMemory",
            "PointCloud469": pc,
            "BlockedClass": "blockedPointCloud"})

    def is_blocked(v):
        return is_struct(v) and \
            fields(v).get("BlockedClass") == "blockedPointCloud"

    def b_getblock(it, a):
        need("getblock", a, 2, 2)
        if not is_blocked(a[0]):
            err("getblock", "blockedPointCloud می‌خواهد")
        f = fields(a[0])
        sub = mat("getblock", a[1], "blockSubscript").ravel()
        size_blocks = np.asarray(f["SizeInBlocks"]).ravel()
        if sub.size != 3 or np.any(sub != np.round(sub)) or \
                np.any(sub < 1) or np.any(sub > size_blocks):
            err("getblock", "blockSubscript در SizeInBlocks است")
        lo = np.array([f["XLimits"][0, 0], f["YLimits"][0, 0],
                       f["ZLimits"][0, 0]])
        block = np.asarray(f["BlockSize"]).ravel()
        blo = lo + (sub - 1) * block
        bhi = blo + block
        pc_f = fields(f["PointCloud469"])
        loc = flat_of(pc_f)
        m = np.all((loc >= blo) & (loc < bhi), axis=1) | \
            np.all((loc >= blo) & (loc <= bhi)
                   & (sub == size_blocks), axis=1)
        return subset(pc_f, np.flatnonzero(m))

    def b_gather(it, a):
        if a and is_blocked(a[0]):
            need("gather", a, 1, 1)
            return fields(a[0])["PointCloud469"]
        return ORIG["gather"](it, a)

    # ---------- RANSAC fits with Confidence / MaxNumTrials ----------
    def ransac(it, name, loc, max_dist, fit, dist_fn, min_pts,
               conf, max_trials, sample_idx=None):
        n = len(loc)
        if n < min_pts:
            err(name, "نقطهٔ کافی نیست")
        pool = np.arange(n) if sample_idx is None else sample_idx
        if len(pool) < min_pts:
            err(name, "sampleIndices کافی نیست")
        rng = rng_of(it)
        best = None
        trials = 0
        needed = max_trials
        while trials < min(max_trials, needed):
            trials += 1
            if len(pool) == min_pts:
                sample = loc[pool]
            else:
                sample = loc[rng.choice(pool, size=min_pts,
                                        replace=False)]
            try:
                model = fit(sample)
            except Exception:
                model = None
            if model is None:
                continue
            inl = dist_fn(model, loc) <= max_dist
            if best is None or inl.sum() > best[1].sum():
                best = (model, inl)
                w = inl.mean()
                if w >= 1.0:
                    break
                if w > 0:
                    denom = math.log(max(1e-12, 1 - w ** min_pts))
                    if denom < 0:
                        needed = int(math.ceil(
                            math.log(1 - conf / 100.0) / denom))
        if best is None or best[1].sum() < min_pts:
            err(name, "مدلی با درون‌نهادهٔ کافی یافت نشد")
        model = fit(loc[best[1]])
        if model is None:
            model, inl = best
        else:
            inl = dist_fn(model, loc) <= max_dist
            if inl.sum() >= min_pts:
                refit = fit(loc[inl])
                if refit is not None:
                    model = refit
                    inl = dist_fn(model, loc) <= max_dist
        return model, inl

    def fit_opts(name, args, allowed_extra):
        o = nv(name, args,
               allowed_extra + ["Confidence", "MaxNumTrials",
                                "sampleIndices"])
        conf = scalar(name, o["Confidence"], "Confidence",
                      positive=True) if "Confidence" in o else 99.0
        if conf >= 100:
            err(name, "Confidence در (0,100) است")
        trials = int(scalar(name, o["MaxNumTrials"],
                            "MaxNumTrials", positive=True)) \
            if "MaxNumTrials" in o else 1000
        sample_idx = None
        return o, conf, trials

    def sample_of(name, o, n):
        if "sampleIndices" not in o:
            return None
        idx = mat(name, o["sampleIndices"],
                  "sampleIndices").ravel()
        if np.any(idx != np.round(idx)) or np.any(idx < 1) or \
                np.any(idx > n):
            err(name, "sampleIndices در بازهٔ نقطه‌هاست")
        return idx.astype(int) - 1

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

    def ref_vector(name, o, pos_args):
        ref = None
        maxang = 5.0
        if pos_args:
            ref = mat(name, pos_args[0],
                      "referenceVector").ravel()
            if len(pos_args) > 1:
                maxang = scalar(name, pos_args[1],
                                "maxAngularDistance", positive=True)
        if "ReferenceVector" in o:
            ref = mat(name, o["ReferenceVector"],
                      "ReferenceVector").ravel()
        if "MaxAngularDistance" in o:
            maxang = scalar(name, o["MaxAngularDistance"],
                            "MaxAngularDistance", positive=True)
        if maxang > 90:
            err(name, "MaxAngularDistance در (0,90] است")
        if ref is not None:
            if ref.size != 3 or np.linalg.norm(ref) == 0:
                err(name, "ReferenceVector بردار سه‌تایی است")
            ref = ref / np.linalg.norm(ref)
        return ref, maxang

    def split_pos_nv(args, max_pos):
        pos = []
        rest = list(args)
        while rest and len(pos) < max_pos and \
                text_of(rest[0]) is None:
            pos.append(rest.pop(0))
        return pos, rest

    def b_fitplane(it, a):
        need("pcfitplane", a, 2)
        loc = loc_of("pcfitplane", a[0])
        loc = loc[np.all(np.isfinite(loc), axis=1)]
        maxd = scalar("pcfitplane", a[1], "maxDistance",
                      positive=True)
        pos, rest = split_pos_nv(a[2:], 2)
        o, conf, trials = fit_opts(
            "pcfitplane", rest,
            ["ReferenceVector", "MaxAngularDistance"])
        ref, maxang = ref_vector("pcfitplane", o, pos)
        (n, d), inl = ransac(
            it, "pcfitplane", loc, maxd, fit_plane,
            lambda m, p: np.abs(p @ m[0] + m[1]), 3, conf, trials,
            sample_of("pcfitplane", o, len(loc)))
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
                              (np.flatnonzero(inl) + 1)
                              .reshape(-1, 1).astype(float),
                              (np.flatnonzero(~inl) + 1)
                              .reshape(-1, 1).astype(float)])

    def fit_sphere(pts):
        A = np.c_[2 * pts, np.ones(len(pts))]
        b = np.sum(pts * pts, axis=1)
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        r2 = sol[3] + np.dot(sol[:3], sol[:3])
        if r2 <= 0:
            return None
        return sol[:3], math.sqrt(r2)

    def b_fitsphere(it, a):
        need("pcfitsphere", a, 2)
        loc = loc_of("pcfitsphere", a[0])
        loc = loc[np.all(np.isfinite(loc), axis=1)]
        maxd = scalar("pcfitsphere", a[1], "maxDistance",
                      positive=True)
        o, conf, trials = fit_opts("pcfitsphere", a[2:], [])
        (c, r), inl = ransac(
            it, "pcfitsphere", loc, maxd, fit_sphere,
            lambda m, p: np.abs(np.linalg.norm(p - m[0], axis=1)
                                - m[1]), 4, conf, trials,
            sample_of("pcfitsphere", o, len(loc)))
        model = struct_of({
            "Parameters": np.array([[c[0], c[1], c[2], r]]),
            "Center": c.reshape(1, 3),
            "Radius": np.array([[r]]), "ModelClass": "sphereModel"})
        return multi_out(it, [model,
                              (np.flatnonzero(inl) + 1)
                              .reshape(-1, 1).astype(float),
                              (np.flatnonzero(~inl) + 1)
                              .reshape(-1, 1).astype(float)])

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
        loc = loc[np.all(np.isfinite(loc), axis=1)]
        maxd = scalar("pcfitcylinder", a[1], "maxDistance",
                      positive=True)
        pos, rest = split_pos_nv(a[2:], 2)
        o, conf, trials = fit_opts(
            "pcfitcylinder", rest,
            ["ReferenceVector", "MaxAngularDistance"])
        ref, maxang = ref_vector("pcfitcylinder", o, pos)
        sample_idx = sample_of("pcfitcylinder", o, len(loc))
        if ref is not None:
            axes = [ref]
        else:
            c0 = loc.mean(axis=0)
            _, _, vt = np.linalg.svd(loc - c0, full_matrices=False)
            axes = [vt[0], vt[1], vt[2]]
        best = None
        for axis in axes:
            axis = axis / np.linalg.norm(axis)
            j = int(np.argmax(np.abs(axis)))
            if axis[j] < 0:
                axis = -axis
            if ref is not None and math.degrees(math.acos(min(
                    1.0, abs(float(np.dot(axis, ref)))))) > maxang:
                continue
            helper = np.eye(3)[int(np.argmin(np.abs(axis)))]
            u = np.cross(axis, helper)
            u /= np.linalg.norm(u)
            v = np.cross(axis, u)
            proj = np.c_[loc @ u, loc @ v]
            try:
                (c2, r), inl = ransac(
                    it, "pcfitcylinder", proj, maxd,
                    lambda p: circle_fit(p),
                    lambda m, p: np.abs(
                        np.linalg.norm(p - m[0], axis=1) - m[1]),
                    3, conf, trials, sample_idx)
            except EvalError:
                continue
            if best is None or inl.sum() > best[0].sum():
                best = (inl, axis, u, v, c2, r)
        if best is None:
            err("pcfitcylinder", "استوانه‌ای یافت نشد")
        inl, axis, u, v, c2, r = best
        center = c2[0] * u + c2[1] * v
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
                              (np.flatnonzero(inl) + 1)
                              .reshape(-1, 1).astype(float),
                              (np.flatnonzero(~inl) + 1)
                              .reshape(-1, 1).astype(float)])

    # ---------- binary PLY / PCD (incl. LZF-compressed PCD) ----------
    def lzf_compress(data):
        out = bytearray()
        table = {}
        i = 0
        lit_start = 0
        n = len(data)

        def emit_literals(end):
            s = lit_start
            while end - s >= 32:
                out.append(31)
                out.extend(data[s:s + 32])
                s += 32
            if end > s:
                out.append(end - s - 1)
                out.extend(data[s:end])
        while i + 2 < n:
            key = data[i:i + 3]
            ref = table.get(key)
            table[key] = i
            if ref is not None and 0 < i - ref < 8192:
                length = 3
                while i + length < n and length < 264 and \
                        data[ref + length] == data[i + length]:
                    length += 1
                emit_literals(i)
                offset = i - ref - 1
                l = length - 2
                if l < 7:
                    out.append((l << 5) | (offset >> 8))
                else:
                    out.append((7 << 5) | (offset >> 8))
                    out.append(l - 7)
                out.append(offset & 0xFF)
                i += length
                lit_start = i
            else:
                i += 1
        emit_literals(n)
        return bytes(out)

    def lzf_decompress(data, expected):
        out = bytearray()
        i = 0
        while i < len(data):
            ctrl = data[i]
            i += 1
            if ctrl < 32:
                ln = ctrl + 1
                out.extend(data[i:i + ln])
                i += ln
            else:
                length = ctrl >> 5
                offset = (ctrl & 0x1F) << 8
                if length == 7:
                    length += data[i]
                    i += 1
                offset += data[i]
                i += 1
                ref = len(out) - offset - 1
                for k in range(length + 2):
                    out.append(out[ref + k])
        if len(out) != expected:
            err("pcread", "PCD فشرده خراب است")
        return bytes(out)

    PLY_TYPES = {"char": "b", "int8": "b", "uchar": "B",
                 "uint8": "B", "short": "h", "int16": "h",
                 "ushort": "H", "uint16": "H", "int": "i",
                 "int32": "i", "uint": "I", "uint32": "I",
                 "float": "f", "float32": "f", "double": "d",
                 "float64": "d"}

    def b_pcwrite(it, a):
        need("pcwrite", a, 2)
        f = pc_of("pcwrite", a[0])
        path = text("pcwrite", a[1], "filename")
        o = nv("pcwrite", a[2:], ["Encoding"])
        enc = text("pcwrite", o["Encoding"], "Encoding",
                   ["ascii", "binary", "compressed"]) \
            if "Encoding" in o else "ascii"
        ext = os.path.splitext(path)[1].lower()
        if ext in (".las", ".laz"):
            err("pcwrite",
                "LAS با lasFileWriter است؛ pcwrite فقط PLY/PCD")
        if ext == ".pcap":
            err("pcwrite", "PCAP با velodyneFileReader است")
        if ext not in (".ply", ".pcd"):
            err("pcwrite", "پسوند .ply یا .pcd است")
        if enc == "compressed" and ext != ".pcd":
            err("pcwrite", "Encoding compressed فقط PCD است")
        loc = flat_of(f)
        shape = org_shape(f)
        try:
            if ext == ".ply":
                props = [("float", "x"), ("float", "y"),
                         ("float", "z")]
                cols = [loc[:, 0], loc[:, 1], loc[:, 2]]
                fmts = ["f", "f", "f"]
                if "Normal" in f:
                    nn = flat_of(f, "Normal")
                    for j, nm in enumerate(("nx", "ny", "nz")):
                        props.append(("float", nm))
                        cols.append(nn[:, j])
                        fmts.append("f")
                if "Color" in f:
                    cc = flat_of(f, "Color")
                    for j, nm in enumerate(("red", "green", "blue")):
                        props.append(("uchar", nm))
                        cols.append(np.clip(np.round(cc[:, j]),
                                            0, 255))
                        fmts.append("B")
                if "Intensity" in f:
                    props.append(("float", "intensity"))
                    cols.append(flat_of(f, "Intensity").ravel())
                    fmts.append("f")
                fmt = "binary_little_endian" if enc == "binary" \
                    else "ascii"
                head = f"ply\nformat {fmt} 1.0\n" \
                       f"element vertex {len(loc)}\n" + "".join(
                           f"property {t} {nm}\n"
                           for t, nm in props) + "end_header\n"
                with open(path, "wb") as fh:
                    fh.write(head.encode("ascii"))
                    if enc == "binary":
                        rec = _struct.Struct("<" + "".join(fmts))
                        for row in zip(*cols):
                            fh.write(rec.pack(*[
                                int(x) if fm == "B" else float(x)
                                for x, fm in zip(row, fmts)]))
                    else:
                        for row in zip(*cols):
                            fh.write((" ".join(
                                "%.17g" % x for x in row)
                                + "\n").encode("ascii"))
            else:
                fields_pcd = ["x", "y", "z"]
                sizes = [4, 4, 4]
                types = ["F", "F", "F"]
                cols = [loc[:, 0], loc[:, 1], loc[:, 2]]
                fmts = ["f", "f", "f"]
                if "Intensity" in f:
                    fields_pcd.append("intensity")
                    sizes.append(4)
                    types.append("F")
                    cols.append(flat_of(f, "Intensity").ravel())
                    fmts.append("f")
                if "Color" in f:
                    cc = np.clip(np.round(flat_of(f, "Color")),
                                 0, 255).astype(np.uint32)
                    rgb = (cc[:, 0] << 16 | cc[:, 1] << 8
                           | cc[:, 2]).astype(np.uint32)
                    fields_pcd.append("rgb")
                    sizes.append(4)
                    types.append("F")
                    cols.append(rgb)  # raw bits, TYPE F
                    fmts.append("I")
                width = shape[1] if shape else len(loc)
                height = shape[0] if shape else 1
                data_tag = {"ascii": "ascii", "binary": "binary",
                            "compressed": "binary_compressed"}[enc]
                head = ("# .PCD v0.7\nVERSION 0.7\n"
                        f"FIELDS {' '.join(fields_pcd)}\n"
                        f"SIZE {' '.join(map(str, sizes))}\n"
                        f"TYPE {' '.join(types)}\n"
                        f"COUNT {' '.join(['1'] * len(fields_pcd))}\n"
                        f"WIDTH {width}\nHEIGHT {height}\n"
                        "VIEWPOINT 0 0 0 1 0 0 0\n"
                        f"POINTS {len(loc)}\nDATA {data_tag}\n")
                with open(path, "wb") as fh:
                    fh.write(head.encode("ascii"))
                    if enc == "ascii":
                        for row in zip(*cols):
                            fh.write((" ".join(
                                "%.17g" % float(x) for x in row)
                                + "\n").encode("ascii"))
                    else:
                        # PCD stores organized row-major (j fastest)
                        order = np.arange(len(loc))
                        if shape:
                            mm, nn_ = shape
                            order = np.array(
                                [j * mm + i for i in range(mm)
                                 for j in range(nn_)])
                        rec = _struct.Struct("<" + "".join(fmts))
                        raw = b"".join(rec.pack(
                            *[c[k] for c in cols]) for k in order)
                        if enc == "binary":
                            fh.write(raw)
                        else:
                            comp = lzf_compress(raw)
                            fh.write(_struct.pack(
                                "<II", len(comp), len(raw)))
                            fh.write(comp)
        except OSError as e:
            err("pcwrite", f"نوشتن فایل نشد: {e.strerror}")
        return np.array([[1.0]])

    def read_ply(raw):
        head_end = raw.find(b"end_header")
        if head_end < 0:
            err("pcread", "سربرگ PLY یافت نشد")
        nl = raw.find(b"\n", head_end)
        head = raw[:nl].decode("ascii", "replace").splitlines()
        fmt = None
        count = None
        props = []
        in_vertex = False
        for ln in head:
            parts = ln.split()
            if not parts:
                continue
            if parts[0] == "format":
                fmt = parts[1]
            elif parts[0] == "element":
                in_vertex = parts[1] == "vertex"
                if in_vertex:
                    count = int(parts[2])
            elif parts[0] == "property" and in_vertex:
                if parts[1] == "list":
                    err("pcread", "property list در PLY پشتیبانی نمی‌شود")
                props.append((parts[1], parts[2]))
        if count is None or fmt is None:
            err("pcread", "سربرگ PLY ناقص است")
        body = raw[nl + 1:]
        names = [p[1] for p in props]
        if fmt == "ascii":
            rows = []
            for ln in body.decode("ascii", "replace").splitlines():
                parts = ln.split()
                if len(parts) >= len(props):
                    rows.append([float(x) for x in
                                 parts[:len(props)]])
                if len(rows) == count:
                    break
            data = np.array(rows, dtype=float).reshape(count, -1)
        elif fmt in ("binary_little_endian",
                     "binary_big_endian"):
            endian = "<" if "little" in fmt else ">"
            rec = _struct.Struct(endian + "".join(
                PLY_TYPES[t] for t, _ in props))
            if len(body) < rec.size * count:
                err("pcread", "بدنهٔ PLY کوتاه است")
            data = np.array([rec.unpack_from(body, i * rec.size)
                             for i in range(count)], dtype=float)
        else:
            err("pcread", f"format PLY ناشناخته: {fmt}")
        col = {nm: data[:, i] for i, nm in enumerate(names)}
        if not all(k in col for k in ("x", "y", "z")):
            err("pcread", "PLY میدان x/y/z ندارد")
        loc = np.c_[col["x"], col["y"], col["z"]]
        kw = {}
        if all(k in col for k in ("red", "green", "blue")):
            kw["color"] = np.c_[col["red"], col["green"],
                                col["blue"]]
        if all(k in col for k in ("nx", "ny", "nz")):
            kw["normal"] = np.c_[col["nx"], col["ny"], col["nz"]]
        if "intensity" in col:
            kw["intensity"] = col["intensity"].reshape(-1, 1)
        return make_pc(loc, **kw)

    def read_pcd(raw):
        head = {}
        pos = 0
        data_tag = None
        for ln in raw.split(b"\n"):
            pos += len(ln) + 1
            parts = ln.decode("ascii", "replace").split()
            if not parts:
                continue
            if parts[0] == "DATA":
                data_tag = parts[1]
                break
            head[parts[0]] = parts[1:]
        if data_tag is None or "FIELDS" not in head:
            err("pcread", "سربرگ PCD یافت نشد")
        fields_pcd = head["FIELDS"]
        sizes = [int(x) for x in head["SIZE"]]
        types = head["TYPE"]
        counts = [int(x) for x in head.get(
            "COUNT", ["1"] * len(fields_pcd))]
        width = int(head["WIDTH"][0])
        height = int(head.get("HEIGHT", ["1"])[0])
        npts = int(head.get("POINTS", [str(width * height)])[0])
        body = raw[pos:]
        type_map = {"F": {4: "f", 8: "d"}, "I": {1: "b", 2: "h",
                                                  4: "i", 8: "q"},
                    "U": {1: "B", 2: "H", 4: "I", 8: "Q"}}
        fmts = []
        for t, s, c in zip(types, sizes, counts):
            fmts.extend([type_map[t][s]] * c)
        if data_tag == "ascii":
            rows = []
            for ln in body.decode("ascii", "replace").splitlines():
                parts = ln.split()
                if len(parts) >= len(fmts):
                    rows.append([float(x) for x in parts[:len(fmts)]])
                if len(rows) == npts:
                    break
            data = np.array(rows, dtype=float).reshape(npts, -1)
        elif data_tag in ("binary", "binary_compressed"):
            rec = _struct.Struct("<" + "".join(fmts))
            if data_tag == "binary_compressed":
                if len(body) < 8:
                    err("pcread", "PCD فشرده کوتاه است")
                comp_len, raw_len = _struct.unpack_from("<II", body)
                body = lzf_decompress(body[8:8 + comp_len], raw_len)
            if len(body) < rec.size * npts:
                err("pcread", "بدنهٔ PCD کوتاه است")
            data = np.array([rec.unpack_from(body, i * rec.size)
                             for i in range(npts)], dtype=float)
        else:
            err("pcread", f"DATA PCD ناشناخته: {data_tag}")
        # expand counts to column names
        cols = {}
        at = 0
        for nm, c in zip(fields_pcd, counts):
            cols[nm] = data[:, at:at + c]
            at += c
        if not all(k in cols for k in ("x", "y", "z")):
            err("pcread", "PCD میدان x/y/z ندارد")
        loc = np.c_[cols["x"].ravel(), cols["y"].ravel(),
                    cols["z"].ravel()]
        kw = {}
        if "intensity" in cols:
            kw["intensity"] = cols["intensity"].reshape(-1, 1)
        if "rgb" in cols:
            if data_tag in ("binary", "binary_compressed"):
                # byte offset of rgb within one record
                off = 0
                for nm, s, c in zip(fields_pcd, sizes, counts):
                    if nm == "rgb":
                        break
                    off += s * c
                packed = np.array([
                    _struct.unpack_from(
                        "<I", body, i * rec.size + off)[0]
                    for i in range(npts)], dtype=np.uint32)
            else:
                vals = cols["rgb"].ravel()
                if np.all(np.isfinite(vals)) and np.all(
                        vals == np.round(vals)) and np.all(
                        (vals >= 0) & (vals <= 0xFFFFFF)):
                    packed = vals.astype(np.uint32)
                else:
                    packed = vals.astype(np.float32).view(np.uint32)
            kw["color"] = np.c_[(packed >> 16) & 255,
                                (packed >> 8) & 255,
                                packed & 255].astype(float)
        if height > 1:
            # stored row-major; house flat order is column-major
            order = np.array([j * height + i for i in range(height)
                              for j in range(width)])
            inv = np.empty_like(order)
            inv[order] = np.arange(len(order))
            loc_org = loc[inv].reshape(width, height, 3) \
                .transpose(1, 0, 2)
            for k in ("color",):
                if k in kw:
                    kw[k] = kw[k][inv].reshape(width, height, 3) \
                        .transpose(1, 0, 2)
            if "intensity" in kw:
                kw["intensity"] = kw["intensity"][inv] \
                    .reshape(width, height).T
            return make_pc(loc_org, **kw)
        return make_pc(loc, **kw)

    def b_pcread(it, a):
        need("pcread", a, 1, 1)
        path = text("pcread", a[0], "filename")
        ext = os.path.splitext(path)[1].lower()
        if ext in (".las", ".laz"):
            err("pcread",
                "LAS با lasFileReader است؛ pcread فقط PLY/PCD")
        if ext == ".pcap":
            err("pcread", "PCAP با velodyneFileReader است")
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as e:
            err("pcread", f"خواندن فایل نشد: {e.strerror}")
        if raw[:3] == b"ply":
            return read_ply(raw)
        if b"FIELDS" in raw[:2048]:
            return read_pcd(raw)
        err("pcread", "قالب فایل PLY/PCD نیست")

    # ---------- class / isa dispatch ----------
    def class_of(v):
        if is_struct(v):
            f = fields(v)
            for key in ("PointCloudClass", "LidarScanClass",
                        "LidarParamsClass", "BlockedClass",
                        "ModelClass", "TformClass"):
                if key in f and isinstance(f[key], str):
                    return f[key]
        return None

    def b_class(it, a):
        if a and class_of(a[0]) is not None:
            need("class", a, 1, 1)
            return class_of(a[0])
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if len(a) == 2 and class_of(a[0]) is not None and \
                text_of(a[1]) is not None:
            return np.array([[text_of(a[1]).strip()
                              == class_of(a[0])]])
        return ORIG["isa"](it, a)

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    EX = "pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;0.5 0.5 0]); "
    add("pointCloud", b_point_cloud,
        "pc = pointCloud(xyz,Name,Value)\nابر نقطه‌ای M×3 یا "
        "سازمان‌یافتهٔ M×N×3 با Color/Normal/Intensity و "
        "IsOrganized و متدهای select و findPointsInROI و "
        "removeInvalidPoints.\nمثال: pc = pointCloud([0 0 0;1 0 0;0 1 0])",
        (-1, 1))
    add("pcdownsample", b_downsample,
        "out = pcdownsample(pc,'gridAverage',gridStep) یا "
        "'random',pct یا 'nonuniformGridSample',maxNumPoints\n"
        "کاهش نمونه؛ random از جریان rng خانه و "
        "nonuniformGridSample اکت‌تری است.\nمثال: " + EX +
        "q = pcdownsample(pc,'random',0.6)", (-1, 1))
    add("pcdenoise", wrap_pc_multi("pcdenoise"),
        "[out,indices] = pcdenoise(pc,'NumNeighbors',k,"
        "'Threshold',t)\nحذف نویز kNN.\nمثال: " + EX +
        "q = pcdenoise(pc)", (-1, 2))
    add("select", b_select,
        "out = select(pc,indices) یا select(pc,mask,"
        "'OutputSize','full')\nزیرمجموعهٔ ابر؛ full سازمان‌یافته "
        "را با NaN نگه می‌دارد.\nمثال: " + EX +
        "q = select(pc,[1 3])", (-1, 1))
    add("removeInvalidPoints", b_remove_invalid,
        "[out,indices] = removeInvalidPoints(pc)\nحذف نقطه‌های "
        "NaN/Inf؛ سازمان‌یافته ناسازمان می‌شود.\nمثال: " + EX +
        "q = removeInvalidPoints(pc)", (-1, 2))
    add("findPointsInROI", b_roi,
        "idx = findPointsInROI(pc,[xmin xmax ymin ymax zmin zmax])\n"
        "شاخص نقطه‌های درون جعبه.\nمثال: " + EX +
        "idx = findPointsInROI(pc,[-1 1 -1 1 -1 1])", (-1, 1))
    add("pcmerge", b_merge,
        "out = pcmerge(a,b,gridStep)\nادغام دو ابر (0 الحاق ساده).\n"
        "مثال: " + EX + "q = pcmerge(pc,pc,0.1)", (-1, 1))
    add("pctransform", b_transform,
        "out = pctransform(pc,tform)\nتبدیل همگن یا "
        "rigidtform3d/affinetform3d.\nمثال: " + EX +
        "q = pctransform(pc,rigidtform3d(eye(3),[1 0 0]))", (-1, 1))
    add("rigidtform3d", make_tform_ctor("rigidtform3d",
                                        "rigidtform3d"),
        "t = rigidtform3d(R,translation) یا "
        "rigidtform3d(rotationAngles,translation) یا "
        "rigidtform3d(A) یا rigidtform3d()\nتبدیل صلب سه‌بعدی.\n"
        "مثال: t = rigidtform3d([0 0 45],[1 2 3])", (-1, 1))
    add("affinetform3d", make_tform_ctor("affinetform3d",
                                         "affinetform3d"),
        "t = affinetform3d(A) یا affinetform3d(R,translation) یا "
        "affinetform3d()\nتبدیل آفین سه‌بعدی.\n"
        "مثال: t = affinetform3d(eye(4))", (-1, 1))
    add("pcfitplane", b_fitplane,
        "[model,inliers,outliers] = pcfitplane(pc,maxDistance,"
        "Name,Value)\nبرازش صفحهٔ RANSAC با ReferenceVector و "
        "Confidence و MaxNumTrials.\nمثال: " + EX +
        "m = pcfitplane(pc,0.1,'Confidence',99)", (-1, 3))
    add("pcfitsphere", b_fitsphere,
        "[model,inliers,outliers] = pcfitsphere(pc,maxDistance,"
        "Name,Value)\nبرازش کرهٔ RANSAC با Confidence و "
        "MaxNumTrials.\nمثال: " + EX +
        "m = pcfitsphere(pc,0.1)", (-1, 3))
    add("pcfitcylinder", b_fitcylinder,
        "[model,inliers,outliers] = pcfitcylinder(pc,maxDistance,"
        "Name,Value)\nبرازش استوانهٔ RANSAC با ReferenceVector و "
        "Confidence و MaxNumTrials.\nمثال: " + EX +
        "m = pcfitcylinder(pc,0.1,'ReferenceVector',[0 0 1])",
        (-1, 3))
    add("pcwrite", b_pcwrite,
        "pcwrite(pc,filename,'Encoding','binary')\nنوشتن PLY/PCD "
        "اسکی یا باینری (PCD فشرده هم هست).\nمثال: " + EX +
        "pcwrite(pc,'cloud.ply','Encoding','binary')", (-1, 1))
    add("pcread", b_pcread,
        "pc = pcread(filename)\nخواندن PLY/PCD اسکی و باینری و "
        "PCD فشرده.\nمثال: " + EX +
        "pcwrite(pc,'cloud.ply'); pc = pcread('cloud.ply')", (-1, 1))
    add("lidarParameters", b_lidar_params,
        "params = lidarParameters(sensorName,horizontalResolution)"
        " یا (verticalResolution,verticalFoV,horizontalResolution)"
        " یا (verticalBeamAngles,horizontalResolution)\nپارامتر "
        "حسگر لیدار برای pcorganize.\nمثال: params = "
        "lidarParameters('HDL32E',1024)", (-1, 1))
    add("pcorganize", b_organize,
        "out = pcorganize(pc,params)\nتبدیل ابر به سازمان‌یافته "
        "M×N×3 با تصویر کروی.\nمثال: " + EX +
        "q = pcorganize(pc,lidarParameters(2,[10 -10],8))", (-1, 1))
    add("pcshow", b_pcshow,
        "ax = pcshow(pc) یا pcshow(xyz,color,Name,Value)\nنمایش "
        "ابر؛ در خانه تصویر ASCII روی صفحهٔ عمود بر "
        "VerticalAxis.\nمثال: " + EX + "pcshow(pc)", (-1, 1))
    add("pcregistericp", b_register_icp,
        "[tform,movingReg,rmse] = pcregistericp(moving,fixed,"
        "Name,Value)\nثبت ICP با Metric و InlierRatio و "
        "InitialTransform.\nمثال: " + EX +
        "t = pcregistericp(pc,pc)", (-1, 3))
    add("pcregisterndt", b_register_ndt,
        "[tform,movingReg,rmse] = pcregisterndt(moving,fixed,"
        "gridStep,Name,Value)\nثبت NDT روی وکسل‌های ابر ثابت.\n"
        "مثال: " + EX + "t = pcregisterndt(pc,pc,2)", (-1, 3))
    add("pcregistercpd", b_register_cpd,
        "[tform,movingReg,rmse] = pcregistercpd(moving,fixed,"
        "Name,Value)\nثبت CPD با Transform برابر Rigid/Affine/"
        "Nonrigid.\nمثال: " + EX + "t = pcregistercpd(pc,pc)",
        (-1, 3))
    add("pc2scan", b_pc2scan,
        "scan = pc2scan(pc,tform,Name,Value)\nتبدیل ابر به اسکن "
        "دوبعدی lidarScan.\nمثال: " + EX + "s = pc2scan(pc)",
        (-1, 1))
    add("lidarScan", b_lidar_scan,
        "scan = lidarScan(ranges,angles) یا lidarScan(cart)\n"
        "اسکن دوبعدی لیدار با Ranges و Angles و Cartesian.\n"
        "مثال: s = lidarScan([1 2],[0 pi/2])", (-1, 1))
    add("pcfitcuboid", b_fitcuboid,
        "model = pcfitcuboid(pc) یا pcfitcuboid(pc,indices)\n"
        "برازش مکعب جهت‌دار؛ model.Parameters نه‌تایی است.\n"
        "مثال: " + EX + "m = pcfitcuboid(pc)", (-1, 1))
    add("segmentGroundFromLidarData", b_segment_ground,
        "idx = segmentGroundFromLidarData(pc,"
        "'ElevationAngleDelta',delta)\nنقاب منطقی نقطه‌های زمین.\n"
        "مثال: " + EX + "g = segmentGroundFromLidarData(pc)",
        (-1, 1))
    add("pccat", b_cat,
        "out = pccat(ptClouds)\nالحاق آرایهٔ ابرها.\nمثال: " + EX +
        "q = pccat([pc pc])", (-1, 1))
    add("pcalign", b_align,
        "out = pcalign(ptClouds,tforms,gridStep)\nهم‌تراز و "
        "ادغام آرایهٔ ابرها.\nمثال: " + EX +
        "q = pcalign([pc pc],[rigidtform3d() rigidtform3d()])",
        (-1, 1))
    add("pcmedian", b_median,
        "out = pcmedian(pc,Name,Value)\nفیلتر میانه؛ سازمان‌یافته "
        "با FilterSize و ناسازمان با Radius.\nمثال: " + EX +
        "q = pcmedian(pc,'Radius',1)", (-1, 1))
    add("pcbin", b_bin,
        "bins = pcbin(pc,gridSize) یا pcbin(pc,gridSize,roi)\n"
        "بین‌بندی فضایی؛ سلول سه‌بعدی شاخص‌ها.\nمثال: " + EX +
        "b = pcbin(pc,[2 2 2])", (-1, 1))
    add("blockedPointCloud", b_blocked,
        "bpc = blockedPointCloud(source,blockSize)\nابر بلوکی با "
        "SizeInBlocks و getblock و gather.\nمثال: " + EX +
        "b = blockedPointCloud(pc,[0.5 0.5])", (-1, 1))
    add("getblock", b_getblock,
        "pc = getblock(bpc,[i j k])\nخواندن یک بلوک از "
        "blockedPointCloud.\nمثال: " + EX +
        "b = blockedPointCloud(pc,[0.5 0.5]); q = getblock(b,[1 1 1])",
        (-1, 1))
    add("class", b_class, ORIG_HELP.get("class", ""), (1, 1))
    add("isa", b_isa, ORIG_HELP.get("isa", ""), (2, 1))
    add("gather", b_gather, ORIG_HELP.get("gather", ""), (-1, 1))
    return S
