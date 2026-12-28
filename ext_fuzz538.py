"""گام ۵۳۸ — هستهٔ Navigation Toolbox (لاین ۲).

هستهٔ نقشه‌برداری و فضای حالت Navigation Toolbox در تراز
غایب بود: نه binaryOccupancyMap و occupancyMap و نه
getOccupancy و setOccupancy و checkOccupancy و inflate و
occupancyMatrix و تبدیل‌های world/local/grid و نه
stateSpaceSE2 و stateSpaceDubins و stateSpaceReedsShepp و
enforceStateBounds و interpolate هیچ‌یک builtin نبودند
(۴٬۱۱۶ نام در آغاز لاین). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: occupancyMap(width,height) با
Resolution پیش‌فرض 1 سلول بر متر و صورت‌های
(rows,cols,resolution,'grid') و (p) و (p,resolution) و
(sourcemap)؛ خانهٔ (1,1) گوشهٔ بالا-چپ شبکه است و
GridLocationInWorld گوشهٔ پایین-چپ؛ getOccupancy بیرون
نقشه DefaultValue می‌دهد و خروجی دوم validPts است و
getOccupancy(map) ماتریس کامل است؛ مثال رسمی p با
p(11:20,11:20)=0.75 و resolution=10 مقدار
getOccupancy(map,[1.5 1])=0.75 و checkOccupancy=1 و
getOccupancy(map,[5 5],'grid')=0.5 و checkOccupancy=-1
می‌دهد؛ checkOccupancy آزاد 0 و اشغال 1 و نامعلوم ‎-1‎
است؛ setOccupancy با قاب world و 'local' و 'grid' و
خروجی validPts؛ inflate شعاع متری را با
ceil(Resolution*radius) به سلول بدل می‌کند و صورت
'grid' شعاع سلولی است؛ stateSpaceSE2 با Name پیش‌فرض
'SE2' و StateBounds پیش‌فرض
[-100 100; -100 100; -3.1416 3.1416] و NumStateVariables
برابر 3 و WeightXY برابر 1 و WeightTheta برابر 0.1؛
stateSpaceDubins با Name برابر 'SE2 Dubins' و
MinTurningRadius پیش‌فرض 1؛ stateSpaceReedsShepp با
MinTurningRadius و ForwardCost و ReverseCost پیش‌فرض 1؛
interpolate(space,state1,state2,ratio) با ratio در
[0,1] و مثال رسمی state1=[2 10 -pi] و
state2=[0 -2.5 -pi/4] و ratio=0.5 برابر
[1 3.7500 -1.9635]. قرارداد مرزی سلول از دو لنگر رسمی
گرفته شد: setOccupancy روی [5 5] در نقشهٔ 10x10 با
Resolution=5 مرکز سلول [4.9 4.9] دارد و مثال p بالا؛
پس شاخص ستون ceil((x-x0)*Resolution) و ردیف از بالا
rows-ceil((y-y0)*Resolution)+1 است. شیءها ساختار خانه‌اند
با میدان کلاس NavClass538 و شبکهٔ درونی Grid538؛
setOccupancy و inflate درجا جهش می‌دهند. ثبت با glob
خودکار ext_*.py است و mr.py دست نخورده و هیچ نام
موجودی override نمی‌شود (distance موجود دست نمی‌خورد).
شاهد فازینگ بذردار در test_fuzz538.py و گزارش
fuzz538-fa.md است.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    cat = "ناوبری"

    MAPS = ("binaryOccupancyMap", "occupancyMap")
    SPACES = ("stateSpaceSE2", "stateSpaceDubins",
              "stateSpaceReedsShepp")
    DEFAULT_BOUNDS = np.array(
        [[-100.0, 100.0], [-100.0, 100.0],
         [-math.pi, math.pi]])

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def arr_of(name, v, what="ورودی"):
        if text_of(v) is not None:
            err(name, f"{what} عددی باشد، نه رشته")
        if isinstance(v, StructArray):
            err(name, f"{what} ماتریس عددی باشد")
        a = as_array(v)
        if not isinstance(a, np.ndarray) or a.ndim != 2:
            err(name, f"{what} ماتریس عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def finite(name, a, what):
        if np.any(~np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a

    def scalar(name, v, what, positive=False):
        a = finite(name, arr_of(name, v, what), what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        x = float(a.ravel()[0])
        if positive and x <= 0:
            err(name, f"{what} مثبت باشد")
        return x

    def struct_of(pairs):
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cls_of(v):
        f = fields_of(v)
        if f is not None:
            return f.get("NavClass538")
        return None

    def num_field(f, key, default):
        v = f.get(key, default)
        a = np.asarray(v, dtype=float)
        return a

    # ---------- map construction ----------
    def make_map(name, grid, resolution, origin_local,
                 local_origin, default_value, extra):
        rows, cols = grid.shape
        pairs = [
            ("NavClass538", name),
            ("Grid538", grid),
            ("Resolution", np.array([[resolution]])),
            ("GridSize", np.array([[rows, cols]],
                                  dtype=float)),
            ("GridOriginInLocal",
             np.array([origin_local], dtype=float)),
            ("LocalOriginInWorld",
             np.array([local_origin], dtype=float)),
            ("GridLocationInWorld",
             np.array([[origin_local[0] + local_origin[0],
                        origin_local[1] + local_origin[1]]],
                      dtype=float)),
            ("XLocalLimits",
             np.array([[origin_local[0],
                        origin_local[0] + cols / resolution]])),
            ("YLocalLimits",
             np.array([[origin_local[1],
                        origin_local[1] + rows / resolution]])),
            ("XWorldLimits",
             np.array([[origin_local[0] + local_origin[0],
                        origin_local[0] + local_origin[0]
                        + cols / resolution]])),
            ("YWorldLimits",
             np.array([[origin_local[1] + local_origin[1],
                        origin_local[1] + local_origin[1]
                        + rows / resolution]])),
            ("DefaultValue", np.array([[default_value]])),
        ]
        pairs.extend(extra)
        return struct_of(pairs)

    def split_nv(name, args, allowed):
        """Split trailing name-value pairs from positional."""
        pos = []
        opts = {}
        i = 0
        while i < len(args):
            t = text_of(args[i])
            if t is not None and t.strip().lower() in (
                    k.lower() for k in allowed):
                if i + 1 >= len(args):
                    err(name, f"مقدار گزینهٔ '{t}' نیست")
                key = next(k for k in allowed
                           if k.lower() == t.strip().lower())
                opts[key] = args[i + 1]
                i += 2
            else:
                pos.append(args[i])
                i += 1
        return pos, opts

    def map_ctor(name):
        binary = name == "binaryOccupancyMap"

        def fn(it, a):
            if not a:
                err(name, f"{name}(width,height) می‌خواهد")
            allowed = ["Resolution", "GridOriginInLocal",
                       "LocalOriginInWorld", "DefaultValue",
                       "FreeThreshold", "OccupiedThreshold",
                       "ProbabilitySaturation"]
            pos, opts = split_nv(name, list(a), allowed)
            resolution = None
            if "Resolution" in opts:
                resolution = scalar(name, opts["Resolution"],
                                    "Resolution", positive=True)
            origin_local = [0.0, 0.0]
            local_origin = [0.0, 0.0]
            for key, target in (
                    ("GridOriginInLocal", "origin"),
                    ("LocalOriginInWorld", "local")):
                if key in opts:
                    v = finite(name, arr_of(name, opts[key],
                                            key), key)
                    if v.size != 2:
                        err(name, f"{key} بردار دو عضوی باشد")
                    if target == "origin":
                        origin_local = [float(v.ravel()[0]),
                                        float(v.ravel()[1])]
                    else:
                        local_origin = [float(v.ravel()[0]),
                                        float(v.ravel()[1])]
            default_value = 0.0 if binary else 0.5
            if "DefaultValue" in opts:
                default_value = scalar(
                    name, opts["DefaultValue"], "DefaultValue")
                if not 0.0 <= default_value <= 1.0:
                    err(name, "DefaultValue در [0,1] باشد")
                if binary and default_value not in (0.0, 1.0):
                    err(name, "DefaultValue دودویی 0 یا 1 باشد")
            free_t, occ_t = 0.2, 0.65
            saturation = [0.001, 0.999]
            if not binary:
                if "FreeThreshold" in opts:
                    free_t = scalar(name, opts["FreeThreshold"],
                                    "FreeThreshold")
                if "OccupiedThreshold" in opts:
                    occ_t = scalar(
                        name, opts["OccupiedThreshold"],
                        "OccupiedThreshold")
                if not (0.0 <= free_t < occ_t <= 1.0):
                    err(name, "FreeThreshold < "
                        "OccupiedThreshold در [0,1] باشد")
                if "ProbabilitySaturation" in opts:
                    v = finite(name, arr_of(
                        name, opts["ProbabilitySaturation"],
                        "ProbabilitySaturation"),
                        "ProbabilitySaturation")
                    if v.size != 2:
                        err(name, "ProbabilitySaturation "
                            "بردار دو عضوی باشد")
                    saturation = [float(v.ravel()[0]),
                                  float(v.ravel()[1])]
                    if not (0.0 <= saturation[0]
                            < saturation[1] <= 1.0):
                        err(name, "ProbabilitySaturation "
                            "نامعتبر است")

            def finish(grid):
                if binary:
                    if np.any((grid != 0.0) & (grid != 1.0)):
                        err(name, "مقادیر نقشهٔ دودویی "
                            "0 یا 1 باشند")
                else:
                    if np.any((grid < 0.0) | (grid > 1.0)):
                        err(name, "احتمال‌ها در [0,1] باشند")
                    grid = np.clip(grid, saturation[0],
                                   saturation[1])
                extra = []
                if not binary:
                    extra = [
                        ("FreeThreshold",
                         np.array([[free_t]])),
                        ("OccupiedThreshold",
                         np.array([[occ_t]])),
                        ("ProbabilitySaturation",
                         np.array([saturation], dtype=float)),
                    ]
                return make_map(name, grid.astype(float),
                                resolution, origin_local,
                                local_origin, default_value,
                                extra)

            # source-map conversion
            if cls_of(pos[0]) in MAPS:
                src = fields_of(pos[0])
                if len(pos) > 2:
                    err(name, f"{name}(sourcemap) می‌خواهد")
                src_res = float(num_field(
                    src, "Resolution", 1.0).ravel()[0])
                if len(pos) == 2:
                    want = scalar(name, pos[1], "resolution",
                                  positive=True)
                    if want != src_res:
                        err(name, "بازنمونه‌برداری نقشهٔ "
                            "منبع ساخته نشده است")
                if resolution is not None \
                        and resolution != src_res:
                    err(name, "بازنمونه‌برداری نقشهٔ منبع "
                        "ساخته نشده است")
                resolution = src_res
                grid = np.array(src["Grid538"], dtype=float)
                if binary and cls_of(pos[0]) == "occupancyMap":
                    occ = float(num_field(
                        src, "OccupiedThreshold",
                        0.65).ravel()[0])
                    grid = (grid > occ).astype(float)
                origin_local = [float(v) for v in num_field(
                    src, "GridOriginInLocal",
                    [0.0, 0.0]).ravel()[:2]]
                local_origin = [float(v) for v in num_field(
                    src, "LocalOriginInWorld",
                    [0.0, 0.0]).ravel()[:2]]
                return finish(grid)

            first = arr_of(name, pos[0], "ورودی نخست")
            if first.size > 1:
                # matrix form (p) / (p,resolution)
                if len(pos) > 2:
                    err(name, f"{name}(p) یا "
                        f"{name}(p,resolution) می‌خواهد")
                if len(pos) == 2:
                    r = scalar(name, pos[1], "resolution",
                               positive=True)
                    if resolution is not None \
                            and resolution != r:
                        err(name, "Resolution دو بار داده شد")
                    resolution = r
                if resolution is None:
                    resolution = 1.0
                return finish(finite(name, first, "p"))

            # width/height or rows/cols 'grid'
            if len(pos) < 2 or len(pos) > 4:
                err(name, f"{name}(width,height) می‌خواهد")
            w = scalar(name, pos[0], "width", positive=True)
            h = scalar(name, pos[1], "height", positive=True)
            grid_form = False
            rest = pos[2:]
            if rest and text_of(rest[-1]) is not None:
                t = text_of(rest[-1]).strip().lower()
                if t != "grid":
                    err(name, "صورت سوم 'grid' باشد")
                grid_form = True
                rest = rest[:-1]
            if len(rest) > 1:
                err(name, "آرگومان اضافی است")
            if rest:
                r = scalar(name, rest[0], "resolution",
                           positive=True)
                if resolution is not None and resolution != r:
                    err(name, "Resolution دو بار داده شد")
                resolution = r
            if resolution is None:
                resolution = 1.0
            if grid_form:
                if w != int(w) or h != int(h):
                    err(name, "rows و cols صحیح باشند")
                rows, cols = int(w), int(h)
            else:
                cols = int(math.ceil(w * resolution - 1e-9))
                rows = int(math.ceil(h * resolution - 1e-9))
            fill = 0.0 if binary else 0.5
            return finish(np.full((rows, cols), fill))

        return fn

    # ---------- map access helpers ----------
    def map_of(name, v):
        if cls_of(v) not in MAPS:
            err(name, "ورودی نخست نقشهٔ اشغال باشد")
        return fields_of(v)

    def map_geom(f):
        grid = f["Grid538"]
        rows, cols = grid.shape
        res = float(num_field(f, "Resolution", 1.0).ravel()[0])
        origin = num_field(f, "GridOriginInLocal",
                           [0.0, 0.0]).ravel()[:2].astype(float)
        local_origin = num_field(
            f, "LocalOriginInWorld",
            [0.0, 0.0]).ravel()[:2].astype(float)
        return grid, rows, cols, res, origin, local_origin

    def points(name, v, what="xy"):
        a = finite(name, arr_of(name, v, what), what)
        if a.size == 0:
            return np.zeros((0, 2))
        if a.shape[1] != 2:
            err(name, f"{what} ماتریس n-by-2 باشد")
        return a

    def frame_of(name, args, idx):
        if len(args) <= idx:
            return "world"
        t = text_of(args[idx])
        if t is None or t.strip().lower() not in (
                "world", "local", "grid"):
            err(name, "قاب 'world' یا 'local' یا 'grid' باشد")
        return t.strip().lower()

    def to_grid(f, pts, frame):
        """Return (ij float array, valid bool array)."""
        grid, rows, cols, res, origin, local_origin = \
            map_geom(f)
        if frame == "grid":
            ij = pts.astype(float)
        else:
            xy = pts.astype(float)
            if frame == "world":
                xy = xy - local_origin
            col = np.ceil((xy[:, 0] - origin[0]) * res)
            from_bottom = np.ceil((xy[:, 1] - origin[1]) * res)
            ij = np.column_stack(
                [rows - from_bottom + 1.0, col])
        valid = (ij[:, 0] >= 1) & (ij[:, 0] <= rows) \
            & (ij[:, 1] >= 1) & (ij[:, 1] <= cols) \
            & (ij[:, 0] == np.floor(ij[:, 0])) \
            & (ij[:, 1] == np.floor(ij[:, 1]))
        return ij, valid

    def grid_centers(f, ij, frame):
        grid, rows, cols, res, origin, local_origin = \
            map_geom(f)
        x = origin[0] + (ij[:, 1] - 0.5) / res
        y = origin[1] + (rows - ij[:, 0] + 0.5) / res
        xy = np.column_stack([x, y])
        if frame == "world":
            xy = xy + local_origin
        return xy

    def values_at(f, ij, valid):
        grid = f["Grid538"]
        default = float(num_field(
            f, "DefaultValue", 0.0).ravel()[0])
        out = np.full(len(ij), default)
        if np.any(valid):
            ii = ij[valid].astype(int)
            out[valid] = grid[ii[:, 0] - 1, ii[:, 1] - 1]
        return out

    def submatrix(name, f, corner, size, frame):
        grid, rows, cols, res, origin, local_origin = \
            map_geom(f)
        default = float(num_field(
            f, "DefaultValue", 0.0).ravel()[0])
        if frame == "grid":
            top = corner
            out_rows, out_cols = int(size[0]), int(size[1])
            out = np.full((out_rows, out_cols), default)
            for di in range(out_rows):
                for dj in range(out_cols):
                    i = int(top[0]) + di
                    j = int(top[1]) + dj
                    if 1 <= i <= rows and 1 <= j <= cols:
                        out[di, dj] = grid[i - 1, j - 1]
            return out
        out_cols = int(round(size[0] * res))
        out_rows = int(round(size[1] * res))
        if out_rows <= 0 or out_cols <= 0:
            err(name, "matSize مثبت باشد")
        # sample at output cell centers from bottom-left
        xs = corner[0] + (np.arange(out_cols) + 0.5) / res
        ys = corner[1] + (np.arange(out_rows) + 0.5) / res
        pts = np.array([[x, y] for y in ys[::-1] for x in xs])
        ij, valid = to_grid(f, pts, frame)
        return values_at(f, ij, valid).reshape(
            out_rows, out_cols)

    def get_occupancy(it, a):
        name = "getOccupancy"
        if not a:
            err(name, "getOccupancy(map) می‌خواهد")
        f = map_of(name, a[0])
        if len(a) == 1:
            return np.array(f["Grid538"], dtype=float)
        if len(a) >= 3 and text_of(a[2]) is None \
                and np.asarray(arr_of(name, a[2], "matSize")
                               ).size == 2 \
                and points(name, a[1]).shape[0] == 1:
            frame = frame_of(name, a, 3)
            if len(a) > 4:
                err(name, "آرگومان اضافی است")
            corner = points(name, a[1])[0]
            size = arr_of(name, a[2], "matSize").ravel()
            return submatrix(name, f, corner, size, frame)
        if len(a) > 3:
            err(name, "آرگومان اضافی است")
        frame = frame_of(name, a, 2)
        pts = points(name, a[1])
        ij, valid = to_grid(f, pts, frame)
        vals = values_at(f, ij, valid).reshape(-1, 1)
        return multi_out(it, [vals,
                              valid.astype(float).reshape(-1, 1)])

    def set_occupancy(it, a):
        name = "setOccupancy"
        if len(a) < 2:
            err(name, "setOccupancy(map,xy,occval) می‌خواهد")
        f = map_of(name, a[0])
        grid, rows, cols, res, origin, local_origin = \
            map_geom(f)
        binary = cls_of(a[0]) == "binaryOccupancyMap"

        def checked(vals):
            vals = np.asarray(vals, dtype=float)
            if np.any(~np.isfinite(vals)) \
                    or np.any((vals < 0.0) | (vals > 1.0)):
                err(name, "occval در [0,1] باشد")
            if binary and np.any((vals != 0.0)
                                 & (vals != 1.0)):
                err(name, "occval دودویی 0 یا 1 باشد")
            if not binary:
                sat = num_field(f, "ProbabilitySaturation",
                                [0.001, 0.999]).ravel()[:2]
                vals = np.clip(vals, sat[0], sat[1])
            return vals

        if len(a) == 2:
            mat = checked(finite(
                name, arr_of(name, a[1], "inputMatrix"),
                "inputMatrix"))
            if mat.shape != (rows, cols):
                err(name, "inputMatrix هم‌اندازهٔ GridSize "
                    "باشد")
            grid[:, :] = mat
            return np.ones((rows * cols, 1))

        frame = frame_of(name, a, 3)
        if len(a) > 4:
            err(name, "آرگومان اضافی است")
        second = arr_of(name, a[1], "xy")
        third = arr_of(name, a[2], "occval")
        # matrix placement form: corner + matrix
        if third.size > 1 and second.size == 2 \
                and not (second.shape[1] == 2
                         and third.shape[1] == 1
                         and third.shape[0] == second.shape[0]):
            mat = checked(finite(name, third, "inputMatrix"))
            corner = second.ravel()
            if frame == "grid":
                top_i, top_j = int(corner[0]), int(corner[1])
                for di in range(mat.shape[0]):
                    for dj in range(mat.shape[1]):
                        i, j = top_i + di, top_j + dj
                        if 1 <= i <= rows and 1 <= j <= cols:
                            grid[i - 1, j - 1] = mat[di, dj]
            else:
                # bottom-left corner; matrix row 1 is top
                for di in range(mat.shape[0]):
                    y = corner[1] + (mat.shape[0] - di - 0.5) / res
                    for dj in range(mat.shape[1]):
                        x = corner[0] + (dj + 0.5) / res
                        ij, valid = to_grid(
                            f, np.array([[x, y]]), frame)
                        if valid[0]:
                            ii = ij[0].astype(int)
                            grid[ii[0] - 1, ii[1] - 1] = \
                                mat[di, dj]
            return np.ones((mat.size, 1))

        pts = points(name, a[1])
        vals = checked(finite(name, third, "occval")).ravel()
        if vals.size == 1:
            vals = np.full(len(pts), vals[0])
        if vals.size != len(pts):
            err(name, "occval اسکالر یا هم‌طول xy باشد")
        ij, valid = to_grid(f, pts, frame)
        if np.any(valid):
            ii = ij[valid].astype(int)
            grid[ii[:, 0] - 1, ii[:, 1] - 1] = vals[valid]
        return valid.astype(float).reshape(-1, 1)

    def check_occupancy(it, a):
        name = "checkOccupancy"
        if not a:
            err(name, "checkOccupancy(map) می‌خواهد")
        f = map_of(name, a[0])
        binary = cls_of(a[0]) == "binaryOccupancyMap"
        free_t = float(num_field(f, "FreeThreshold",
                                 0.2).ravel()[0])
        occ_t = float(num_field(f, "OccupiedThreshold",
                                0.65).ravel()[0])

        def status(vals, valid):
            out = np.full(len(vals), -1.0)
            if binary:
                out[valid & (vals == 1.0)] = 1.0
                out[valid & (vals == 0.0)] = 0.0
            else:
                out[valid & (vals > occ_t)] = 1.0
                out[valid & (vals < free_t)] = 0.0
            return out

        if len(a) == 1:
            grid = f["Grid538"]
            vals = grid.ravel()
            return status(vals, np.ones(len(vals), bool)) \
                .reshape(grid.shape)
        if len(a) > 3:
            err(name, "آرگومان اضافی است")
        frame = frame_of(name, a, 2)
        pts = points(name, a[1])
        ij, valid = to_grid(f, pts, frame)
        vals = values_at(f, ij, valid)
        out = status(vals, valid).reshape(-1, 1)
        return multi_out(it, [out,
                              valid.astype(float).reshape(-1, 1)])

    def inflate(it, a):
        name = "inflate"
        if len(a) < 2 or len(a) > 3:
            err(name, "inflate(map,radius) می‌خواهد")
        f = map_of(name, a[0])
        grid, rows, cols, res, origin, local_origin = \
            map_geom(f)
        radius = scalar(name, a[1], "radius")
        if radius < 0:
            err(name, "radius نامنفی باشد")
        if len(a) == 3:
            t = text_of(a[2])
            if t is None or t.strip().lower() != "grid":
                err(name, "قاب سوم 'grid' باشد")
            if radius != int(radius):
                err(name, "gridradius صحیح باشد")
            cells = int(radius)
        else:
            cells = int(math.ceil(res * radius - 1e-9))
        if cells == 0:
            return np.array([[0.0]])
        binary = cls_of(a[0]) == "binaryOccupancyMap"
        occ_t = float(num_field(f, "OccupiedThreshold",
                                0.65).ravel()[0])
        src = np.array(grid, dtype=float)
        if binary:
            mask = src == 1.0
        else:
            mask = src > occ_t
        out = np.array(grid, dtype=float)
        offsets = [(di, dj)
                   for di in range(-cells, cells + 1)
                   for dj in range(-cells, cells + 1)
                   if di * di + dj * dj <= cells * cells]
        src_i, src_j = np.nonzero(mask)
        for i, j in zip(src_i, src_j):
            v = 1.0 if binary else src[i, j]
            for di, dj in offsets:
                ii, jj = i + di, j + dj
                if 0 <= ii < rows and 0 <= jj < cols:
                    if v > out[ii, jj]:
                        out[ii, jj] = v
        grid[:, :] = out
        return np.array([[float(cells)]])

    def occupancy_matrix(it, a):
        name = "occupancyMatrix"
        if len(a) != 1:
            err(name, "occupancyMatrix(map) می‌خواهد")
        f = map_of(name, a[0])
        return np.array(f["Grid538"], dtype=float)

    def make_convert(name, kind):
        def fn(it, a):
            if len(a) != 2:
                err(name, f"{name}(map,xy) می‌خواهد")
            f = map_of(name, a[0])
            pts = points(name, a[1])
            grid, rows, cols, res, origin, local_origin = \
                map_geom(f)
            if kind == "world2grid":
                ij, _ = to_grid(f, pts, "world")
                return ij
            if kind == "local2grid":
                ij, _ = to_grid(f, pts, "local")
                return ij
            if kind == "grid2world":
                return grid_centers(f, pts, "world")
            if kind == "grid2local":
                return grid_centers(f, pts, "local")
            if kind == "world2local":
                return pts - local_origin
            return pts + local_origin  # local2world
        return fn

    # ---------- state spaces ----------
    def space_ctor(name):
        def fn(it, a):
            bounds = np.array(DEFAULT_BOUNDS, dtype=float)
            opts = {}
            pos = []
            i = 0
            allowed = ["MinTurningRadius", "ForwardCost",
                       "ReverseCost", "WeightXY",
                       "WeightTheta"]
            while i < len(a):
                t = text_of(a[i])
                if t is not None and t.strip().lower() in (
                        k.lower() for k in allowed):
                    if i + 1 >= len(a):
                        err(name, f"مقدار گزینهٔ '{t}' نیست")
                    key = next(k for k in allowed
                               if k.lower()
                               == t.strip().lower())
                    opts[key] = a[i + 1]
                    i += 2
                else:
                    pos.append(a[i])
                    i += 1
            if len(pos) > 1:
                err(name, f"{name}(bounds) می‌خواهد")
            if pos:
                b = finite(name, arr_of(name, pos[0],
                                        "bounds"), "bounds")
                if b.shape != (3, 2):
                    err(name, "bounds ماتریس 3-by-2 باشد")
                if np.any(b[:, 0] > b[:, 1]):
                    err(name, "کران پایین از بالا بزرگ‌تر "
                        "نباشد")
                bounds = b
            if name == "stateSpaceSE2":
                pairs = [
                    ("NavClass538", name),
                    ("Name", "SE2"),
                    ("StateBounds", bounds),
                    ("NumStateVariables", np.array([[3.0]])),
                    ("WeightXY", np.array([[
                        scalar(name, opts["WeightXY"],
                               "WeightXY", positive=True)
                        if "WeightXY" in opts else 1.0]])),
                    ("WeightTheta", np.array([[
                        scalar(name, opts["WeightTheta"],
                               "WeightTheta", positive=True)
                        if "WeightTheta" in opts else 0.1]])),
                ]
            elif name == "stateSpaceDubins":
                pairs = [
                    ("NavClass538", name),
                    ("Name", "SE2 Dubins"),
                    ("StateBounds", bounds),
                    ("NumStateVariables", np.array([[3.0]])),
                    ("MinTurningRadius", np.array([[
                        scalar(name, opts["MinTurningRadius"],
                               "MinTurningRadius",
                               positive=True)
                        if "MinTurningRadius" in opts
                        else 1.0]])),
                ]
            else:
                # Name verbatim from the official page,
                # which reads 'SE2 Dubins' for this class.
                pairs = [
                    ("NavClass538", name),
                    ("Name", "SE2 Dubins"),
                    ("StateBounds", bounds),
                    ("NumStateVariables", np.array([[3.0]])),
                    ("MinTurningRadius", np.array([[
                        scalar(name, opts["MinTurningRadius"],
                               "MinTurningRadius",
                               positive=True)
                        if "MinTurningRadius" in opts
                        else 1.0]])),
                    ("ForwardCost", np.array([[
                        scalar(name, opts["ForwardCost"],
                               "ForwardCost", positive=True)
                        if "ForwardCost" in opts else 1.0]])),
                    ("ReverseCost", np.array([[
                        scalar(name, opts["ReverseCost"],
                               "ReverseCost", positive=True)
                        if "ReverseCost" in opts else 1.0]])),
                ]
            return struct_of(pairs)
        return fn

    def space_of(name, v):
        if cls_of(v) not in SPACES:
            err(name, "ورودی نخست فضای حالت SE(2) باشد")
        return fields_of(v)

    def states(name, v, what):
        a = finite(name, arr_of(name, v, what), what)
        if a.size == 0:
            return np.zeros((0, 3))
        if a.shape[1] != 3:
            err(name, f"{what} ماتریس n-by-3 باشد")
        return a

    def enforce_bounds(it, a):
        name = "enforceStateBounds"
        if len(a) != 2:
            err(name, "enforceStateBounds(space,states) "
                "می‌خواهد")
        f = space_of(name, a[0])
        bounds = num_field(f, "StateBounds",
                           DEFAULT_BOUNDS).astype(float)
        s = np.array(states(name, a[1], "states"),
                     dtype=float)
        if len(s):
            s[:, 2] = (s[:, 2] + math.pi) % (2 * math.pi) \
                - math.pi
            s = np.minimum(np.maximum(s, bounds[:, 0]),
                           bounds[:, 1])
        return s

    def interpolate(it, a):
        name = "interpolate"
        if len(a) != 4:
            err(name, "interpolate(space,state1,state2,"
                "ratio) می‌خواهد")
        f = space_of(name, a[0])
        if cls_of(a[0]) != "stateSpaceSE2":
            err(name, "درون‌یابی منحنی Dubins و "
                "Reeds-Shepp ساخته نشده است")
        s1 = states(name, a[1], "state1")
        s2 = states(name, a[2], "state2")
        if len(s1) != 1 or len(s2) != 1:
            err(name, "state1 و state2 بردار سه‌عضوی باشند")
        ratio = finite(name, arr_of(name, a[3], "ratio"),
                       "ratio").ravel()
        if np.any((ratio < 0.0) | (ratio > 1.0)):
            err(name, "ratio در [0,1] باشد")
        dtheta = (s2[0, 2] - s1[0, 2] + math.pi) \
            % (2 * math.pi) - math.pi
        out = np.empty((len(ratio), 3))
        out[:, 0] = s1[0, 0] + ratio * (s2[0, 0] - s1[0, 0])
        out[:, 1] = s1[0, 1] + ratio * (s2[0, 1] - s1[0, 1])
        theta = s1[0, 2] + ratio * dtheta
        out[:, 2] = (theta + math.pi) % (2 * math.pi) \
            - math.pi
        # keep exact endpoints (official example prints
        # -3.1416 for ratio 0, not +pi)
        out[ratio == 0.0, 2] = s1[0, 2]
        out[ratio == 1.0, 2] = s2[0, 2]
        return out

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("binaryOccupancyMap", map_ctor("binaryOccupancyMap"),
        "map = binaryOccupancyMap(width,height,resolution)\n"
        "نقشهٔ اشغال دودویی دوبعدی؛ Resolution پیش‌فرض 1 "
        "سلول بر متر و صورت‌های (rows,cols,resolution,"
        "'grid') و (p) و (p,resolution) و (sourcemap) "
        "مستند است؛ خانهٔ (1,1) بالا-چپ شبکه است.\n"
        "مثال: m = binaryOccupancyMap(10,10,5); "
        "s = m.GridSize(1)", (-1, 1))
    add("occupancyMap", map_ctor("occupancyMap"),
        "map = occupancyMap(width,height,resolution)\n"
        "نقشهٔ اشغال احتمالی دوبعدی؛ Resolution پیش‌فرض 1 "
        "و FreeThreshold و OccupiedThreshold و "
        "ProbabilitySaturation و DefaultValue مستند است.\n"
        "مثال: m = occupancyMap(10,10,20); "
        "s = m.GridSize(1)", (-1, 1))
    add("getOccupancy", get_occupancy,
        "occVal = getOccupancy(map,xy)\n"
        "مقدار اشغال مکان‌های قاب world و با 'local' و "
        "'grid'؛ بیرون نقشه DefaultValue و خروجی دوم "
        "validPts؛ getOccupancy(map) ماتریس کامل است.\n"
        "مثال: m = occupancyMap(10,10); "
        "v = getOccupancy(m,[5 5]); s = v(1)", (-1, 2))
    add("setOccupancy", set_occupancy,
        "setOccupancy(map,xy,occval)\n"
        "نشاندن مقدار اشغال در قاب world و با 'local' و "
        "'grid'؛ خروجی validPts و صورت ماتریس کامل "
        "setOccupancy(map,inputMatrix) مستند است.\n"
        "مثال: m = binaryOccupancyMap(10,10,5); "
        "setOccupancy(m,[5 5],1); "
        "v = getOccupancy(m,[5 5]); s = v(1)", (-1, 1))
    add("checkOccupancy", check_occupancy,
        "occStatus = checkOccupancy(map,xy)\n"
        "وضعیت اشغال: آزاد 0 و اشغال 1 و نامعلوم ‎-1‎ "
        "بر پایهٔ FreeThreshold و OccupiedThreshold؛ "
        "checkOccupancy(map) ماتریس وضعیت است.\n"
        "مثال: m = occupancyMap(10,10); "
        "v = checkOccupancy(m,[5 5]); s = v(1)", (-1, 2))
    add("inflate", inflate,
        "inflate(map,radius)\n"
        "بادکردن هر مکان اشغال به شعاع متری با "
        "ceil(Resolution*radius) سلول؛ صورت 'grid' شعاع "
        "سلولی است.\n"
        "مثال: m = binaryOccupancyMap(10,10,10); "
        "setOccupancy(m,[5 5],1); inflate(m,0.5); "
        "v = getOccupancy(m,[5.4 5]); s = v(1)", (-1, 1))
    add("occupancyMatrix", occupancy_matrix,
        "occMatrix = occupancyMatrix(map)\n"
        "بدل نقشهٔ اشغال به ماتریس شبکه.\n"
        "مثال: m = binaryOccupancyMap(4,3); "
        "a = occupancyMatrix(m); s = a(1,1)", (-1, 1))
    add("world2grid", make_convert("world2grid", "world2grid"),
        "ij = world2grid(map,xyWorld)\n"
        "بدل مختصات جهان به شاخص شبکه [row col] از "
        "گوشهٔ بالا-چپ.\n"
        "مثال: m = occupancyMap(10,10); "
        "ij = world2grid(m,[1.5 1]); s = ij(1,1)", (-1, 1))
    add("grid2world", make_convert("grid2world", "grid2world"),
        "xy = grid2world(map,ij)\n"
        "بدل شاخص شبکه به مختصات مرکز سلول در جهان.\n"
        "مثال: m = binaryOccupancyMap(10,10); "
        "xy = grid2world(m,[1 1]); s = xy(1,1)", (-1, 1))
    add("local2grid", make_convert("local2grid", "local2grid"),
        "ij = local2grid(map,xyLocal)\n"
        "بدل مختصات محلی به شاخص شبکه [row col].\n"
        "مثال: m = occupancyMap(10,10); "
        "ij = local2grid(m,[1.5 1]); s = ij(1,1)", (-1, 1))
    add("grid2local", make_convert("grid2local", "grid2local"),
        "xy = grid2local(map,ij)\n"
        "بدل شاخص شبکه به مختصات مرکز سلول در قاب محلی.\n"
        "مثال: m = occupancyMap(10,10); "
        "xy = grid2local(m,[1 1]); s = xy(1,1)", (-1, 1))
    add("world2local",
        make_convert("world2local", "world2local"),
        "xyLocal = world2local(map,xyWorld)\n"
        "بدل مختصات جهان به محلی با LocalOriginInWorld.\n"
        "مثال: m = occupancyMap(10,10); "
        "xy = world2local(m,[1 2]); s = xy(1,1)", (-1, 1))
    add("local2world",
        make_convert("local2world", "local2world"),
        "xyWorld = local2world(map,xyLocal)\n"
        "بدل مختصات محلی به جهان با LocalOriginInWorld.\n"
        "مثال: m = occupancyMap(10,10); "
        "xy = local2world(m,[1 2]); s = xy(1,1)", (-1, 1))
    add("stateSpaceSE2", space_ctor("stateSpaceSE2"),
        "space = stateSpaceSE2(bounds)\n"
        "فضای حالت SE(2) با حالت [x y theta]؛ StateBounds "
        "پیش‌فرض [-100 100; -100 100; -pi pi] و WeightXY "
        "برابر 1 و WeightTheta برابر 0.1.\n"
        "مثال: ss = stateSpaceSE2(); "
        "s = ss.NumStateVariables(1)", (-1, 1))
    add("stateSpaceDubins", space_ctor("stateSpaceDubins"),
        "space = stateSpaceDubins(bounds)\n"
        "فضای حالت Dubins با MinTurningRadius پیش‌فرض 1.\n"
        "مثال: ss = stateSpaceDubins(); "
        "s = ss.MinTurningRadius(1)", (-1, 1))
    add("stateSpaceReedsShepp",
        space_ctor("stateSpaceReedsShepp"),
        "space = stateSpaceReedsShepp(bounds)\n"
        "فضای حالت Reeds-Shepp با MinTurningRadius و "
        "ForwardCost و ReverseCost پیش‌فرض 1.\n"
        "مثال: ss = stateSpaceReedsShepp(); "
        "s = ss.ForwardCost(1)", (-1, 1))
    add("enforceStateBounds", enforce_bounds,
        "states = enforceStateBounds(space,states)\n"
        "کاستن حالت‌ها به StateBounds فضای حالت.\n"
        "مثال: ss = stateSpaceSE2(); "
        "s = enforceStateBounds(ss,[200 0 0]); "
        "v = s(1,1)", (-1, 1))
    add("interpolate", interpolate,
        "interpStates = interpolate(space,state1,state2,"
        "ratio)\n"
        "درون‌یابی میان دو حالت SE(2) با ratio در [0,1]؛ "
        "مثال رسمی نیمه‌راه [2 10 -pi] و [0 -2.5 -pi/4] "
        "برابر [1 3.75 -1.9635] است.\n"
        "مثال: ss = stateSpaceSE2(); "
        "s = interpolate(ss,[0 0 0],[2 4 0],0.5); "
        "v = s(1,1)", (-1, 1))
    return S
