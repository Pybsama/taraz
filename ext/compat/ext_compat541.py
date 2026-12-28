# -*- coding: utf-8 -*-
"""گام ۵۴۱ — بستن کاتالوگ D1 تا D8 هستهٔ Navigation Toolbox
گام ۵۳۸.

قرارداد هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده
شد (plannerRRT/plannerAStarGrid/validatorOccupancyMap/
controllerPurePursuit/controllerVFH/mobileRobotPRM/
rangeSensor/lidarSensor، occupancyMap3D/signedDistanceMap/
mapLayer/multiLayerMap، raycast/rayIntersection/insertRay/
updateOccupancy/buildMap/move/syncWith، navPath/
stateSpaceSE3/sampleUniform/sampleGaussian و distance/
interpolate فضاهای حالت). ثبت با glob خودکار ext_*.py است و
این ماژول پس از ext_fuzz538 و ext_compat537 بار می‌شود، پس
overrideها برای حالت‌های غیرناوبری به پیاده‌سازی پیشین
واگذار می‌کنند؛ mr.py دست نخورده. شیءها struct نشانگردار با
میدان NavClass538 گام ۵۳۸‌اند؛ فراخوانی مستقیم obj(x) در
مفسر نمایه‌سازی struct است، پس اجرای شیء سیستمی با
step(obj,...) مستند انجام می‌شود (نیمه‌بستهٔ صادقانه).

D1 نیمه: هر نه نام مستند ساخته شد؛ نام کاتالوگ
stateValidatorOccupancyMap در سند MathWorks نیست و نام
مستند validatorOccupancyMap است، پس آن نام رد شد و پین D1
می‌ماند (به پیشینهٔ gate/noiseGate گام ۵۳۷).
D2 نیمه: occupancyMap3D (دیکشنری واکسل به‌جای octree)،
signedDistanceMap، mapLayer و multiLayerMap ساخته شدند.
D3 نیمه: raycast/rayIntersection/insertRay/updateOccupancy/
buildMap/move/syncWith با لنگر مستند insertRay
(0.7000 سپس 0.8448) ساخته شدند.
D4 نیمه: navPath و stateSpaceSE3 و نمونه‌برداری و dispatch
‏distance ساخته شدند؛ فرمول دقیق وزن‌دهی SE2/SE3 در استخراج
سند کامل نبود و برچسب خورده است.
D5 نیمه: interpolate منحنی Dubins با شش خانوادهٔ بهینه و
Reeds-Shepp با خانواده‌های جلو/عقب Dubins؛ مجموعهٔ کامل
۴۸ کلمه‌ای Reeds-Shepp ساخته نشد.
D6 نیمه: سازندهٔ بی‌آرگومان نقشه و بازنمونه‌برداری نقشهٔ
منبع ساخته شد؛ سازندهٔ بی‌پرانتز stateSpaceSE2 بدون تغییر
mr.py ممکن نیست و می‌ماند.
D7 نیمه: class/isa/isobject/fieldnames/properties برای
شیءهای ناوبری درست شد و جهش شبکه از راه alias از گام ۵۳۸
کار می‌کرد؛ میدان‌های مشتق پس از انتساب ویژگی خودکار
به‌روز نمی‌شوند و می‌ماند.
D8: آستانه‌ها و نام پیش‌فرض Reeds-Shepp از سند تأیید شد؛
باقی ابهام‌ها برچسب‌خورده می‌مانند.
"""
import math


def register(H):
    import copy as _copy
    import heapq

    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "ناوبری"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    MAPS = ("binaryOccupancyMap", "occupancyMap")
    LAYER_MAPS = ("signedDistanceMap", "mapLayer")
    SPACES = ("stateSpaceSE2", "stateSpaceDubins",
              "stateSpaceReedsShepp", "stateSpaceSE3")
    NAV_CLASSES = MAPS + LAYER_MAPS + SPACES + (
        "plannerRRT", "plannerAStarGrid",
        "validatorOccupancyMap", "controllerPurePursuit",
        "controllerVFH", "mobileRobotPRM", "rangeSensor",
        "lidarSensor", "occupancyMap3D", "multiLayerMap",
        "navPath")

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

    def make_obj(cls, pairs):
        return struct_of([("NavClass538", cls)] + list(pairs))

    def fnum(f, key, default):
        v = f.get(key, default)
        return np.asarray(v, dtype=float)

    def fscalar(f, key, default):
        return float(fnum(f, key, default).ravel()[0])

    def split_nv(name, args, allowed):
        pos, opts, i = [], {}, 0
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

    def wrap_pi(x):
        return (x + math.pi) % (2.0 * math.pi) - math.pi

    def rng_of(it):
        r = getattr(it, "_rng", None)
        if r is None:
            r = np.random.default_rng()
            it._rng = r
        return r

    def call_handle(it, name, handle, args):
        fn = getattr(it, "call_handle", None)
        if fn is None:
            err(name, "فراخوانی function handle در این مفسر "
                "ممکن نیست")
        return fn(handle, list(args), 1)

    # ---------- geometry (same convention as step 538) ----
    def geom(f):
        grid = f["Grid538"]
        rows, cols = grid.shape[:2]
        res = fscalar(f, "Resolution", 1.0)
        origin = fnum(f, "GridOriginInLocal",
                      [0.0, 0.0]).ravel()[:2].astype(float)
        local_origin = fnum(f, "LocalOriginInWorld",
                            [0.0, 0.0]).ravel()[:2].astype(float)
        return grid, rows, cols, res, origin, local_origin

    def to_grid(f, pts, frame):
        grid, rows, cols, res, origin, lo = geom(f)
        if frame == "grid":
            ij = pts.astype(float)
        else:
            xy = pts.astype(float)
            if frame == "world":
                xy = xy - lo
            col = np.ceil((xy[:, 0] - origin[0]) * res)
            fb = np.ceil((xy[:, 1] - origin[1]) * res)
            ij = np.column_stack([rows - fb + 1.0, col])
        valid = (ij[:, 0] >= 1) & (ij[:, 0] <= rows) \
            & (ij[:, 1] >= 1) & (ij[:, 1] <= cols) \
            & (ij[:, 0] == np.floor(ij[:, 0])) \
            & (ij[:, 1] == np.floor(ij[:, 1]))
        return ij, valid

    def grid_centers(f, ij, frame):
        grid, rows, cols, res, origin, lo = geom(f)
        x = origin[0] + (ij[:, 1] - 0.5) / res
        y = origin[1] + (rows - ij[:, 0] + 0.5) / res
        xy = np.column_stack([x, y])
        if frame == "world":
            xy = xy + lo
        return xy

    def points2(name, v, what="xy"):
        a = finite(name, arr_of(name, v, what), what)
        if a.size == 0:
            return np.zeros((0, 2))
        if a.shape[1] != 2:
            err(name, f"{what} ماتریس n-by-2 باشد")
        return a

    def frame_of(name, args, idx, default="world"):
        if len(args) <= idx:
            return default
        t = text_of(args[idx])
        if t is None or t.strip().lower() not in (
                "world", "local", "grid"):
            err(name, "قاب 'world' یا 'local' یا 'grid' باشد")
        return t.strip().lower()

    def make_grid_map(cls, grid, resolution, origin_local,
                      local_origin, default_value, extra):
        rows, cols = grid.shape[:2]
        pairs = [
            ("Grid538", grid),
            ("Resolution", np.array([[resolution]])),
            ("GridSize", np.array([[rows, cols]], dtype=float)),
            ("GridOriginInLocal",
             np.array([origin_local], dtype=float)),
            ("LocalOriginInWorld",
             np.array([local_origin], dtype=float)),
            ("GridLocationInWorld", np.array(
                [[origin_local[0] + local_origin[0],
                  origin_local[1] + local_origin[1]]],
                dtype=float)),
            ("XLocalLimits", np.array(
                [[origin_local[0],
                  origin_local[0] + cols / resolution]])),
            ("YLocalLimits", np.array(
                [[origin_local[1],
                  origin_local[1] + rows / resolution]])),
            ("XWorldLimits", np.array(
                [[origin_local[0] + local_origin[0],
                  origin_local[0] + local_origin[0]
                  + cols / resolution]])),
            ("YWorldLimits", np.array(
                [[origin_local[1] + local_origin[1],
                  origin_local[1] + local_origin[1]
                  + rows / resolution]])),
            ("DefaultValue", np.array([[default_value]])),
        ]
        pairs.extend(extra)
        return make_obj(cls, pairs)

    def refresh_geom_fields(f):
        grid, rows, cols, res, origin, lo = geom(f)
        f["GridSize"] = np.array([[rows, cols]], dtype=float)
        f["GridLocationInWorld"] = np.array(
            [[origin[0] + lo[0], origin[1] + lo[1]]],
            dtype=float)
        f["XLocalLimits"] = np.array(
            [[origin[0], origin[0] + cols / res]])
        f["YLocalLimits"] = np.array(
            [[origin[1], origin[1] + rows / res]])
        f["XWorldLimits"] = np.array(
            [[origin[0] + lo[0],
              origin[0] + lo[0] + cols / res]])
        f["YWorldLimits"] = np.array(
            [[origin[1] + lo[1],
              origin[1] + lo[1] + rows / res]])

    def cell_free(f, cls, i, j):
        """True/False/None(unknown) for 0-based cell."""
        grid = f["Grid538"]
        v = float(grid[i, j])
        if cls == "binaryOccupancyMap" \
                or cls == "signedDistanceMap":
            return v == 0.0
        if cls == "occupancyMap":
            if v < fscalar(f, "FreeThreshold", 0.2):
                return True
            if v > fscalar(f, "OccupiedThreshold", 0.65):
                return False
            return None
        return v == 0.0

    def segment_free(f, cls, p, q):
        grid, rows, cols, res, origin, lo = geom(f)
        length = float(np.hypot(*(q - p)))
        steps = max(1, int(math.ceil(length * res * 2)))
        for s in range(steps + 1):
            pt = p + (q - p) * (s / steps)
            ij, valid = to_grid(f, pt.reshape(1, 2), "world")
            if not valid[0]:
                return False
            i, j = int(ij[0, 0]) - 1, int(ij[0, 1]) - 1
            if cell_free(f, cls, i, j) is not True:
                return False
        return True

    # ---------- Dubins / Reeds-Shepp curves ----------------
    def _mod2pi(x):
        return x % (2.0 * math.pi)

    def dubins_words(s1, s2, radius):
        """Shortest Dubins word; returns (total_m, segments)
        with segments [(kind, length_m)], kind in L/R/S."""
        dx = (s2[0] - s1[0]) / radius
        dy = (s2[1] - s1[1]) / radius
        d = math.hypot(dx, dy)
        theta = math.atan2(dy, dx)
        alpha = _mod2pi(s1[2] - theta)
        beta = _mod2pi(s2[2] - theta)
        sa, sb = math.sin(alpha), math.sin(beta)
        ca, cb = math.cos(alpha), math.cos(beta)
        cab = math.cos(alpha - beta)
        words = []

        def add(kinds, t, p, q):
            if t is not None and p is not None \
                    and q is not None and p >= -1e-12:
                words.append((t + p + q, list(zip(
                    kinds, [max(t, 0.0), max(p, 0.0),
                            max(q, 0.0)]))))

        # LSL
        p2 = 2 + d * d - 2 * cab + 2 * d * (sa - sb)
        if p2 >= 0:
            tmp = math.atan2(cb - ca, d + sa - sb)
            add("LSL", _mod2pi(-alpha + tmp), math.sqrt(p2),
                _mod2pi(beta - tmp))
        # RSR
        p2 = 2 + d * d - 2 * cab + 2 * d * (sb - sa)
        if p2 >= 0:
            tmp = math.atan2(ca - cb, d - sa + sb)
            add("RSR", _mod2pi(alpha - tmp), math.sqrt(p2),
                _mod2pi(-beta + tmp))
        # LSR
        p2 = -2 + d * d + 2 * cab + 2 * d * (sa + sb)
        if p2 >= 0:
            p = math.sqrt(p2)
            tmp = math.atan2(-ca - cb, d + sa + sb) \
                - math.atan2(-2.0, p)
            add("LSR", _mod2pi(-alpha + tmp), p,
                _mod2pi(-_mod2pi(beta) + tmp))
        # RSL
        p2 = d * d - 2 + 2 * cab - 2 * d * (sa + sb)
        if p2 >= 0:
            p = math.sqrt(p2)
            tmp = math.atan2(ca + cb, d - sa - sb) \
                - math.atan2(2.0, p)
            add("RSL", _mod2pi(alpha - tmp), p,
                _mod2pi(beta - tmp))
        # RLR
        tmp = (6 - d * d + 2 * cab
               + 2 * d * (sa - sb)) / 8.0
        if abs(tmp) <= 1:
            p = _mod2pi(2 * math.pi - math.acos(tmp))
            t = _mod2pi(alpha - math.atan2(ca - cb,
                                           d - sa + sb)
                        + p / 2.0)
            q = _mod2pi(alpha - beta - t + p)
            add("RLR", t, p, q)
        # LRL
        tmp = (6 - d * d + 2 * cab
               + 2 * d * (sb - sa)) / 8.0
        if abs(tmp) <= 1:
            p = _mod2pi(2 * math.pi - math.acos(tmp))
            t = _mod2pi(-alpha - math.atan2(ca - cb,
                                            d + sa - sb)
                        + p / 2.0)
            q = _mod2pi(_mod2pi(beta) - alpha - t + p)
            add("LRL", t, p, q)
        if not words:
            return None
        total, segs = min(words, key=lambda w: w[0])
        return total * radius, [(k, v * radius)
                                 for k, v in segs]

    def curve_pose(s1, segs, radius, arclen):
        """Pose at arclength along Dubins segments."""
        x, y, th = float(s1[0]), float(s1[1]), float(s1[2])
        remain = arclen
        for kind, length in segs:
            take = min(remain, length)
            if take > 0:
                if kind == "S":
                    x += take * math.cos(th)
                    y += take * math.sin(th)
                else:
                    turn = take / radius
                    if kind == "L":
                        cx = x - radius * math.sin(th)
                        cy = y + radius * math.cos(th)
                        th2 = th + turn
                        x = cx + radius * math.sin(th2)
                        y = cy - radius * math.cos(th2)
                        th = th2
                    else:
                        cx = x + radius * math.sin(th)
                        cy = y - radius * math.cos(th)
                        th2 = th - turn
                        x = cx - radius * math.sin(th2)
                        y = cy + radius * math.cos(th2)
                        th = th2
            remain -= take
            if remain <= 1e-15:
                break
        return np.array([x, y, wrap_pi(th)])

    def curve_plan(cls, f, s1, s2):
        """(cost, total_length, pose_at_fraction) for
        Dubins/ReedsShepp.  RS: best of forward Dubins and
        reverse Dubins (labelled remainder)."""
        radius = fscalar(f, "MinTurningRadius", 1.0)
        if radius <= 0:
            err(cls, "MinTurningRadius مثبت باشد")
        fwd = dubins_words(s1, s2, radius)
        if fwd is None:
            err(cls, "منحنی Dubins یافت نشد")
        if cls == "stateSpaceDubins":
            total, segs = fwd
            return total, total, lambda r: curve_pose(
                s1, segs, radius, r * total)
        fc = fscalar(f, "ForwardCost", 1.0)
        rc = fscalar(f, "ReverseCost", 1.0)
        # reverse driving = forward Dubins in reversed time
        # with turn direction flipped (mirror y/theta)
        rev_start = np.array([s2[0], -s2[1], -s2[2]])
        rev_end = np.array([s1[0], -s1[1], -s1[2]])
        rev = dubins_words(rev_start, rev_end, radius)
        options = [(fwd[0] * fc, fwd[0], "fwd", fwd[1])]
        if rev is not None:
            options.append((rev[0] * rc, rev[0], "rev",
                            rev[1]))
        cost, total, mode, segs = min(options,
                                      key=lambda o: o[0])
        if mode == "fwd":
            return cost, total, lambda r: curve_pose(
                s1, segs, radius, r * total)

        def pose_rev(r):
            p = curve_pose(rev_start, segs, radius,
                           (1.0 - r) * total)
            return np.array([p[0], -p[1], wrap_pi(-p[2])])
        return cost, total, pose_rev

    # ---------- state spaces --------------------------------
    def space_dim(f):
        return int(fscalar(f, "NumStateVariables", 3))

    def space_bounds(f):
        return np.asarray(f["StateBounds"], dtype=float)

    def enforce_bounds(cls, f, states):
        states = np.array(states, dtype=float)
        bounds = space_bounds(f)
        out = states.copy()
        if cls == "stateSpaceSE3":
            for k in range(3):
                lo, hi = bounds[k]
                out[:, k] = np.clip(out[:, k], lo, hi)
            q = out[:, 3:7]
            n = np.linalg.norm(q, axis=1)
            bad = n == 0
            q[bad] = [1.0, 0.0, 0.0, 0.0]
            n[bad] = 1.0
            out[:, 3:7] = q / n[:, None]
            return out
        out[:, 2] = [wrap_pi(v) for v in out[:, 2]]
        for k in range(3):
            lo, hi = bounds[k]
            if np.isfinite(lo) and np.isfinite(hi):
                out[:, k] = np.clip(out[:, k], lo, hi)
        return out

    def quat_angle(q1, q2):
        d = abs(float(np.dot(q1, q2)))
        return 2.0 * math.acos(min(1.0, d))

    def space_distance(cls, f, s1, s2):
        s1 = np.asarray(s1, dtype=float)
        s2 = np.asarray(s2, dtype=float)
        if cls == "stateSpaceSE2":
            wxy = fscalar(f, "WeightXY", 1.0)
            wth = fscalar(f, "WeightTheta", 0.1)
            dth = wrap_pi(s2[2] - s1[2])
            return math.sqrt((wxy * (s2[0] - s1[0])) ** 2
                             + (wxy * (s2[1] - s1[1])) ** 2
                             + (wth * dth) ** 2)
        if cls in ("stateSpaceDubins",
                   "stateSpaceReedsShepp"):
            return curve_plan(cls, f, s1, s2)[0]
        if cls == "stateSpaceSE3":
            wxyz = fscalar(f, "WeightXYZ", 1.0)
            wq = fscalar(f, "WeightQuaternion", 0.1)
            q1 = s1[3:7] / max(np.linalg.norm(s1[3:7]),
                               1e-300)
            q2 = s2[3:7] / max(np.linalg.norm(s2[3:7]),
                               1e-300)
            return math.sqrt(
                (wxyz * float(np.linalg.norm(
                    s2[:3] - s1[:3]))) ** 2
                + (wq * quat_angle(q1, q2)) ** 2)
        err("distance", "فضای حالت نامعتبر است")

    def space_interpolate(cls, f, s1, s2, ratio):
        s1 = np.asarray(s1, dtype=float)
        s2 = np.asarray(s2, dtype=float)
        if ratio == 0.0:
            return s1.copy()
        if ratio == 1.0:
            return s2.copy()
        if cls == "stateSpaceSE2":
            out = s1 + ratio * (s2 - s1)
            out[2] = wrap_pi(
                s1[2] + ratio * wrap_pi(s2[2] - s1[2]))
            return out
        if cls in ("stateSpaceDubins",
                   "stateSpaceReedsShepp"):
            return curve_plan(cls, f, s1, s2)[2](ratio)
        if cls == "stateSpaceSE3":
            out = np.empty(7)
            out[:3] = s1[:3] + ratio * (s2[:3] - s1[:3])
            q1 = s1[3:7] / np.linalg.norm(s1[3:7])
            q2 = s2[3:7] / np.linalg.norm(s2[3:7])
            dot = float(np.dot(q1, q2))
            if dot < 0:
                q2 = -q2
                dot = -dot
            if dot > 0.9995:
                q = q1 + ratio * (q2 - q1)
                q = q / np.linalg.norm(q)
            else:
                ang = math.acos(min(1.0, dot))
                q = (math.sin((1 - ratio) * ang) * q1
                     + math.sin(ratio * ang) * q2) \
                    / math.sin(ang)
            out[3:7] = q
            return out
        err("interpolate", "فضای حالت نامعتبر است")

    def states_arg(name, v, dim, what="states"):
        a = finite(name, arr_of(name, v, what), what)
        if a.size == 0:
            return np.zeros((0, dim))
        if a.shape[1] != dim:
            err(name, f"{what} ماتریس n-by-{dim} باشد")
        return a

    # ---------- D2: map variants ----------------------------
    def parse_map_args(name, a, allowed, default_res=1.0):
        pos, opts = split_nv(name, list(a), allowed)
        res = default_res
        origin_local = [0.0, 0.0]
        local_origin = [0.0, 0.0]
        if "Resolution" in opts:
            res = scalar(name, opts["Resolution"],
                         "Resolution", positive=True)
        for key in ("GridOriginInLocal", "LocalOriginInWorld"):
            if key in opts:
                v = finite(name, arr_of(name, opts[key], key),
                           key).ravel()
                if v.size != 2:
                    err(name, f"{key} بردار دو عضوی باشد")
                if key == "GridOriginInLocal":
                    origin_local = [float(v[0]), float(v[1])]
                else:
                    local_origin = [float(v[0]), float(v[1])]
        return pos, opts, res, origin_local, local_origin

    def resample_grid(src_f, src_grid, new_res):
        """Sample source at new cell centres (world frame)."""
        grid, rows, cols, res, origin, lo = geom(src_f)
        width = cols / res
        height = rows / res
        ncols = int(math.ceil(width * new_res - 1e-9))
        nrows = int(math.ceil(height * new_res - 1e-9))
        xs = origin[0] + lo[0] + (np.arange(ncols) + 0.5) \
            / new_res
        ys = origin[1] + lo[1] + (np.arange(nrows) + 0.5) \
            / new_res
        pts = np.array([[x, y] for y in ys[::-1]
                        for x in xs])
        ij, valid = to_grid(src_f, pts, "world")
        trailing = src_grid.shape[2:]
        out = np.zeros((nrows, ncols) + trailing)
        default = fscalar(src_f, "DefaultValue", 0.0)
        out[:] = default
        if np.any(valid):
            ii = ij[valid].astype(int)
            out.reshape(-1, *trailing)[valid] = \
                src_grid[ii[:, 0] - 1, ii[:, 1] - 1]
        return out

    def source_geometry(src_f):
        origin = [float(v) for v in fnum(
            src_f, "GridOriginInLocal", [0, 0]).ravel()[:2]]
        lo = [float(v) for v in fnum(
            src_f, "LocalOriginInWorld", [0, 0]).ravel()[:2]]
        return origin, lo

    def binary_grid_of(cls, f):
        grid = np.asarray(f["Grid538"], dtype=float)
        if cls == "binaryOccupancyMap" \
                or cls == "signedDistanceMap":
            return (grid != 0).astype(float)
        if cls == "occupancyMap":
            occ = fscalar(f, "OccupiedThreshold", 0.65)
            return (grid > occ).astype(float)
        if cls == "mapLayer":
            return (grid[:, :, 0] != 0).astype(float) \
                if grid.ndim > 2 else (grid != 0).astype(float)
        err("binaryOccupancyMap", "نقشهٔ منبع نامعتبر است")

    def map_ctor541(name):
        binary = name == "binaryOccupancyMap"

        def fn(it, a):
            if not a:
                # documented default form; size 10x10 m at
                # resolution 1 (labelled inference, D6)
                return ORIG[name](it, [np.array([[10.0]]),
                                       np.array([[10.0]])])
            allowed = ["Resolution", "GridOriginInLocal",
                       "LocalOriginInWorld", "DefaultValue",
                       "FreeThreshold", "OccupiedThreshold",
                       "ProbabilitySaturation", "LayerName"]
            pos, opts = split_nv(name, list(a), allowed)
            layer_name = None
            if "LayerName" in opts:
                layer_name = text_of(opts["LayerName"])
                if layer_name is None:
                    err(name, "LayerName رشته باشد")
            src_cls = cls_of(pos[0]) if pos else None
            if src_cls in MAPS + LAYER_MAPS:
                src_f = fields_of(pos[0])
                src_res = fscalar(src_f, "Resolution", 1.0)
                want = src_res
                if len(pos) == 2:
                    want = scalar(name, pos[1], "resolution",
                                  positive=True)
                elif len(pos) > 2:
                    err(name, f"{name}(sourcemap,resolution) "
                        "می‌خواهد")
                if "Resolution" in opts:
                    want = scalar(name, opts["Resolution"],
                                  "Resolution", positive=True)
                if binary:
                    grid = binary_grid_of(src_cls, src_f)
                elif src_cls == "occupancyMap":
                    grid = np.array(src_f["Grid538"],
                                    dtype=float)
                elif src_cls == "mapLayer":
                    g = np.asarray(src_f["Grid538"],
                                   dtype=float)
                    grid = g[:, :, 0] if g.ndim > 2 else g
                    grid = np.clip(grid, 0.001, 0.999)
                else:
                    grid = np.where(
                        binary_grid_of(src_cls, src_f) > 0,
                        0.999, 0.001)
                if want != src_res:
                    tmp = dict(src_f)
                    tmp["Grid538"] = grid
                    grid = resample_grid(tmp, grid, want)
                origin, lo = source_geometry(src_f)
                extra = []
                if not binary:
                    extra = [
                        ("FreeThreshold", np.array([[0.2]])),
                        ("OccupiedThreshold",
                         np.array([[0.65]])),
                        ("ProbabilitySaturation",
                         np.array([[0.001, 0.999]])),
                    ]
                obj = make_grid_map(
                    name, grid.astype(float), want, origin, lo,
                    0.0 if binary else 0.5, extra)
                if layer_name is not None:
                    fields_of(obj)["LayerName"] = layer_name
                return obj
            # delegate ordinary forms, then attach LayerName
            rest = []
            for k, v in opts.items():
                if k != "LayerName":
                    rest += [k, v]
            obj = ORIG[name](it, list(pos) + rest)
            if layer_name is not None:
                fields_of(obj)["LayerName"] = layer_name
            return obj
        return fn

    def signed_distance_ctor(it, a):
        name = "signedDistanceMap"
        allowed = ["Resolution", "GridOriginInLocal",
                   "LocalOriginInWorld", "DefaultValue",
                   "InterpolationMethod", "LayerName"]
        pos, opts, res, origin, lo = parse_map_args(
            name, a, allowed)
        interp = "linear"
        if "InterpolationMethod" in opts:
            t = text_of(opts["InterpolationMethod"])
            if t is None or t.strip().lower() not in (
                    "none", "linear"):
                err(name, "InterpolationMethod 'none' یا "
                    "'linear' باشد")
            interp = t.strip().lower()
        default = 0.0
        if "DefaultValue" in opts:
            default = scalar(name, opts["DefaultValue"],
                             "DefaultValue")
        layer_name = text_of(opts["LayerName"]) \
            if "LayerName" in opts else "signedDistanceMap"
        if not pos:
            grid = np.zeros((10, 10))
        elif cls_of(pos[0]) in MAPS + LAYER_MAPS:
            src_f = fields_of(pos[0])
            grid = binary_grid_of(cls_of(pos[0]), src_f)
            src_res = fscalar(src_f, "Resolution", 1.0)
            want = res
            if len(pos) == 2:
                want = scalar(name, pos[1], "resolution",
                              positive=True)
            elif len(pos) > 2:
                err(name, "signedDistanceMap(sourcemap,"
                    "resolution) می‌خواهد")
            if "Resolution" not in opts and len(pos) < 2:
                want = src_res
            if want != src_res:
                tmp = dict(src_f)
                tmp["Grid538"] = grid
                grid = resample_grid(tmp, grid, want)
            res = want
            origin, lo = source_geometry(src_f)
        else:
            first = arr_of(name, pos[0], "ورودی نخست")
            if first.size > 1:
                grid = finite(name, first, "mapmatrix")
                if np.any((grid != 0) & (grid != 1)):
                    err(name, "mapmatrix دودویی باشد")
                if len(pos) == 2:
                    res = scalar(name, pos[1], "resolution",
                                 positive=True)
                elif len(pos) > 2:
                    err(name, "signedDistanceMap(mapmatrix,"
                        "resolution) می‌خواهد")
            else:
                if len(pos) < 2 or len(pos) > 4:
                    err(name, "signedDistanceMap(width,height)"
                        " می‌خواهد")
                w = scalar(name, pos[0], "width",
                           positive=True)
                h = scalar(name, pos[1], "height",
                           positive=True)
                rest = pos[2:]
                grid_form = False
                if rest and text_of(rest[-1]) is not None:
                    if text_of(rest[-1]).strip().lower() \
                            != "grid":
                        err(name, "صورت سوم 'grid' باشد")
                    grid_form = True
                    rest = rest[:-1]
                if rest:
                    res = scalar(name, rest[0], "resolution",
                                 positive=True)
                if grid_form:
                    rows, cols = int(w), int(h)
                else:
                    cols = int(math.ceil(w * res - 1e-9))
                    rows = int(math.ceil(h * res - 1e-9))
                grid = np.zeros((rows, cols))
        extra = [("DataType", "double"),
                 ("InterpolationMethod", interp),
                 ("LayerName", layer_name)]
        return make_grid_map(name, grid.astype(float), res,
                             origin, lo, default, extra)

    def map_layer_ctor(it, a):
        name = "mapLayer"
        allowed = ["Resolution", "GridOriginInLocal",
                   "LocalOriginInWorld", "DefaultValue",
                   "LayerName", "GetTransformFcn",
                   "SetTransformFcn"]
        pos, opts, res, origin, lo = parse_map_args(
            name, a, allowed)
        default = 0.0
        if "DefaultValue" in opts:
            default = scalar(name, opts["DefaultValue"],
                             "DefaultValue")
        layer_name = text_of(opts["LayerName"]) \
            if "LayerName" in opts else "mapLayer"
        if not pos:
            grid = np.full((10, 10), default)
        elif cls_of(pos[0]) in MAPS + LAYER_MAPS:
            src_f = fields_of(pos[0])
            grid = np.array(src_f["Grid538"], dtype=float)
            res = fscalar(src_f, "Resolution", 1.0)
            if "Resolution" in opts:
                want = scalar(name, opts["Resolution"],
                              "Resolution", positive=True)
                if want != res:
                    grid = resample_grid(src_f, grid, want)
                    res = want
            origin, lo = source_geometry(src_f)
            if len(pos) > 1:
                err(name, "mapLayer(sourceMap) می‌خواهد")
        else:
            first_raw = pos[0]
            if text_of(first_raw) is not None:
                err(name, "mapLayer(mapData) می‌خواهد")
            first = as_array(first_raw)
            if not isinstance(first, np.ndarray):
                err(name, "mapData آرایهٔ عددی باشد")
            if first.size > 1 or len(pos) == 1:
                if len(pos) > 2:
                    err(name, "mapLayer(mapData) می‌خواهد")
                grid = np.asarray(first, dtype=float)
                if grid.ndim == 2 and len(pos) == 2:
                    res = scalar(name, pos[1], "resolution",
                                 positive=True)
                if grid.ndim < 2:
                    grid = grid.reshape(1, -1)
            else:
                if len(pos) < 2 or len(pos) > 4:
                    err(name, "mapLayer(rows,cols,'grid') "
                        "می‌خواهد")
                w = scalar(name, pos[0], "width",
                           positive=True)
                h = scalar(name, pos[1], "height",
                           positive=True)
                rest = pos[2:]
                grid_form = False
                if rest and text_of(rest[-1]) is not None:
                    if text_of(rest[-1]).strip().lower() \
                            != "grid":
                        err(name, "صورت سوم 'grid' باشد")
                    grid_form = True
                    rest = rest[:-1]
                if rest:
                    res = scalar(name, rest[0], "resolution",
                                 positive=True)
                if grid_form:
                    rows, cols = int(w), int(h)
                else:
                    cols = int(math.ceil(w * res - 1e-9))
                    rows = int(math.ceil(h * res - 1e-9))
                grid = np.full((rows, cols), default)
        extra = [
            ("DataSize", np.array([grid.shape], dtype=float)),
            ("DataType", "double"),
            ("LayerName", layer_name),
            ("GetTransformFcn",
             opts.get("GetTransformFcn", np.zeros((0, 0)))),
            ("SetTransformFcn",
             opts.get("SetTransformFcn", np.zeros((0, 0)))),
        ]
        return make_grid_map(name, grid.astype(float), res,
                             origin, lo, default, extra)

    def cell_items(v):
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for item in row:
                    out.append(item)
            return out
        return None

    def multi_layer_ctor(it, a):
        name = "multiLayerMap"
        allowed = ["Resolution", "GridOriginInLocal",
                   "LocalOriginInWorld"]
        pos, opts, res, origin, lo = parse_map_args(
            name, a, allowed)
        layers = []
        if pos:
            items = cell_items(pos[0])
            if items is None:
                items = list(pos)
            for item in items:
                if cls_of(item) not in MAPS + LAYER_MAPS:
                    err(name, "لایه‌ها نقشه باشند")
                layers.append(item)
        if not layers:
            layers = [map_layer_ctor(it, [])]
        first_f = fields_of(layers[0])
        grid0 = np.asarray(first_f["Grid538"], dtype=float)
        res0 = fscalar(first_f, "Resolution", 1.0)
        origin0, lo0 = source_geometry(first_f)
        if "Resolution" in opts:
            res0 = res
        if "GridOriginInLocal" in opts:
            origin0 = origin
        if "LocalOriginInWorld" in opts:
            lo0 = lo
        names = []
        for layer in layers:
            lf = fields_of(layer)
            names.append(lf.get("LayerName", cls_of(layer)))
        extra = [
            ("Layers541", layers),
            ("NumLayers", np.array([[len(layers)]],
                                   dtype=float)),
            ("LayerNames", CellArray([names])),
            ("DataSize", CellArray([[
                np.array([np.asarray(
                    fields_of(l)["Grid538"]).shape],
                    dtype=float) for l in layers]])),
        ]
        obj = make_grid_map(name, np.array(grid0[:, :, 0]
                                           if grid0.ndim > 2
                                           else grid0),
                            res0, origin0, lo0, 0.0, extra)
        f = fields_of(obj)
        f["DefaultValue"] = CellArray([[
            np.array([[fscalar(fields_of(l),
                                "DefaultValue", 0.0)]])
            for l in layers]])
        return obj

    def sync_layers(f):
        layers = f.get("Layers541", [])
        for layer in layers:
            lf = fields_of(layer)
            for key in ("GridOriginInLocal",
                        "LocalOriginInWorld", "Resolution"):
                if key in f:
                    lf[key] = np.array(f[key], dtype=float)
            refresh_geom_fields(lf)
        return layers

    def layer_by_name(name, f, layer_name):
        layers = sync_layers(f)
        for layer in layers:
            lf = fields_of(layer)
            if lf.get("LayerName", cls_of(layer)) == layer_name:
                return layer
        err(name, f"لایهٔ '{layer_name}' نیست")

    # occupancyMap3D: sparse voxel dict in arrays
    def occupancy3d_ctor(it, a):
        name = "occupancyMap3D"
        allowed = ["Resolution", "FreeThreshold",
                   "OccupiedThreshold",
                   "ProbabilitySaturation"]
        pos, opts = split_nv(name, list(a), allowed)
        res = 1.0
        if pos:
            if len(pos) > 1:
                err(name, "occupancyMap3D(res) می‌خواهد")
            res = scalar(name, pos[0], "res", positive=True)
        if "Resolution" in opts:
            res = scalar(name, opts["Resolution"],
                         "Resolution", positive=True)
        free_t = scalar(name, opts["FreeThreshold"],
                        "FreeThreshold") \
            if "FreeThreshold" in opts else 0.2
        occ_t = scalar(name, opts["OccupiedThreshold"],
                       "OccupiedThreshold") \
            if "OccupiedThreshold" in opts else 0.65
        if not (0.0 <= free_t < occ_t <= 1.0):
            err(name, "FreeThreshold < OccupiedThreshold "
                "در [0,1] باشد")
        sat = [0.001, 0.999]
        if "ProbabilitySaturation" in opts:
            v = finite(name, arr_of(
                name, opts["ProbabilitySaturation"],
                "ProbabilitySaturation"),
                "ProbabilitySaturation").ravel()
            if v.size != 2 or not (0 <= v[0] < v[1] <= 1):
                err(name, "ProbabilitySaturation نامعتبر است")
            sat = [float(v[0]), float(v[1])]
        return make_obj(name, [
            ("VoxelKeys541", np.zeros((0, 3))),
            ("VoxelVals541", np.zeros((0, 1))),
            ("Resolution", np.array([[res]])),
            ("FreeThreshold", np.array([[free_t]])),
            ("OccupiedThreshold", np.array([[occ_t]])),
            ("ProbabilitySaturation",
             np.array([sat], dtype=float)),
        ])

    def voxel_key(f, pts):
        res = fscalar(f, "Resolution", 1.0)
        return np.floor(pts * res).astype(np.int64)

    def voxel_get(f, pts):
        keys = voxel_key(f, pts)
        store = {tuple(k): float(v) for k, v in zip(
            f["VoxelKeys541"].astype(np.int64),
            f["VoxelVals541"].ravel())}
        return np.array([store.get(tuple(k), 0.5)
                         for k in keys])

    def voxel_set(f, pts, vals):
        keys = voxel_key(f, pts)
        store = {tuple(k): float(v) for k, v in zip(
            f["VoxelKeys541"].astype(np.int64),
            f["VoxelVals541"].ravel())}
        sat = fnum(f, "ProbabilitySaturation",
                   [0.001, 0.999]).ravel()[:2]
        for k, v in zip(keys, vals):
            store[tuple(k)] = float(np.clip(v, sat[0],
                                            sat[1]))
        items = sorted(store.items())
        new_keys = np.array([k for k, _ in items],
                            dtype=float).reshape(-1, 3)
        new_vals = np.array([[v] for _, v in items],
                            dtype=float).reshape(-1, 1)
        for field, new in (("VoxelKeys541", new_keys),
                           ("VoxelVals541", new_vals)):
            old = f[field]
            old.resize(new.shape, refcheck=False)
            old[:] = new

    def logodds_update(p_old, p_obs, sat):
        def logit(p):
            p = np.clip(p, 1e-12, 1 - 1e-12)
            return np.log(p / (1.0 - p))
        lo = logit(np.asarray(p_old, dtype=float)) \
            + logit(np.asarray(p_obs, dtype=float))
        p = 1.0 / (1.0 + np.exp(-lo))
        return np.clip(p, sat[0], sat[1])

    def points3(name, v, what="xyz"):
        a = finite(name, arr_of(name, v, what), what)
        if a.size == 0:
            return np.zeros((0, 3))
        if a.shape[1] != 3:
            err(name, f"{what} ماتریس n-by-3 باشد")
        return a

    # ---------- map data access (D2/D3) ---------------------
    def layer_data(f):
        return np.array(f["Grid538"], dtype=float)

    def get_map_data(it, a):
        name = "getMapData"
        if not a:
            err(name, "getMapData(map) می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "multiLayerMap":
            layers = sync_layers(f)
            if len(a) == 1:
                return CellArray([[layer_data(fields_of(l))
                                   for l in layers]])
            lname = text_of(a[1])
            if lname is None:
                err(name, "نام لایه رشته باشد")
            layer = layer_by_name(name, f, lname)
            if len(a) == 2:
                return layer_data(fields_of(layer))
            return get_map_data(it, [layer] + list(a[2:]))
        if cls not in MAPS + LAYER_MAPS:
            err(name, "ورودی نخست نقشهٔ لایه‌ای باشد")
        data = layer_data(f)
        if len(a) == 1:
            out = data
        elif len(a) >= 3 and text_of(a[2]) is None \
                and arr_of(name, a[2], "mapSize").size == 2 \
                and points2(name, a[1]).shape[0] == 1:
            frame = frame_of(name, a, 3)
            corner = points2(name, a[1])[0]
            size = arr_of(name, a[2], "mapSize").ravel()
            if frame == "grid":
                top = corner.astype(int)
                out_rows, out_cols = int(size[0]), int(size[1])
                pts = np.array(
                    [[top[0] + di, top[1] + dj]
                     for di in range(out_rows)
                     for dj in range(out_cols)], dtype=float)
                ij, valid = to_grid(f, pts, "grid")
            else:
                grid, rows, cols, res, origin, lo = geom(f)
                out_cols = int(round(size[0] * res))
                out_rows = int(round(size[1] * res))
                xs = corner[0] + (np.arange(out_cols) + 0.5) \
                    / res
                ys = corner[1] + (np.arange(out_rows) + 0.5) \
                    / res
                pts = np.array([[x, y] for y in ys[::-1]
                                for x in xs])
                ij, valid = to_grid(f, pts, frame)
            trailing = data.shape[2:]
            out = np.full((len(ij),) + trailing,
                          fscalar(f, "DefaultValue", 0.0)
                          if np.isscalar(f.get(
                              "DefaultValue", 0.0))
                          or np.asarray(f.get(
                              "DefaultValue")).size == 1
                          else 0.0)
            if np.any(valid):
                ii = ij[valid].astype(int)
                out[valid] = data[ii[:, 0] - 1,
                                  ii[:, 1] - 1]
            out = out.reshape((out_rows, out_cols)
                              + trailing)
        else:
            frame = frame_of(name, a, 2)
            if len(a) > 3:
                err(name, "آرگومان اضافی است")
            pts = points2(name, a[1])
            ij, valid = to_grid(f, pts, frame)
            trailing = data.shape[2:]
            out = np.full((len(pts),) + trailing,
                          fscalar(f, "DefaultValue", 0.0))
            if np.any(valid):
                ii = ij[valid].astype(int)
                out[valid] = data[ii[:, 0] - 1,
                                  ii[:, 1] - 1]
            if not trailing:
                out = out.reshape(-1, 1)
        handle = f.get("GetTransformFcn")
        if handle is not None and not (
                isinstance(handle, np.ndarray)
                and handle.size == 0):
            return call_handle(it, name, handle, [out])
        return out

    def set_map_data(it, a):
        name = "setMapData"
        if len(a) < 2:
            err(name, "setMapData(map,...) می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "multiLayerMap":
            lname = text_of(a[1])
            if lname is None:
                err(name, "نام لایه رشته باشد")
            layer = layer_by_name(name, f, lname)
            return set_map_data(it, [layer] + list(a[2:]))
        if cls not in MAPS + LAYER_MAPS:
            err(name, "ورودی نخست نقشهٔ لایه‌ای باشد")
        grid = f["Grid538"]
        handle = f.get("SetTransformFcn")
        if len(a) == 2:
            mat = as_array(a[1])
            if not isinstance(mat, np.ndarray) \
                    or mat.shape != grid.shape:
                err(name, "ماتریس هم‌اندازهٔ نقشه باشد")
            vals = np.asarray(mat, dtype=float)
            if handle is not None and not (
                    isinstance(handle, np.ndarray)
                    and handle.size == 0):
                vals = np.asarray(call_handle(
                    it, name, handle, [vals]), dtype=float)
            grid[:] = vals
            return np.ones((grid.shape[0] * grid.shape[1], 1))
        frame = frame_of(name, a, 3)
        if len(a) > 4:
            err(name, "آرگومان اضافی است")
        corner = points2(name, a[1])
        vals_raw = as_array(a[2])
        if not isinstance(vals_raw, np.ndarray):
            err(name, "مقادیر عددی باشند")
        vals = np.asarray(vals_raw, dtype=float)
        if handle is not None and not (
                isinstance(handle, np.ndarray)
                and handle.size == 0):
            vals = np.asarray(call_handle(
                it, name, handle, [vals]), dtype=float)
        # matrix placement: corner + matrix (anchor form)
        if corner.shape[0] == 1 and vals.ndim >= 2 \
                and vals.shape[0] > 1 or (
                    corner.shape[0] == 1
                    and vals.ndim == 3):
            if frame == "grid":
                top_i, top_j = int(corner[0, 0]), \
                    int(corner[0, 1])
                inb = np.zeros(vals.shape[:2])
                for di in range(vals.shape[0]):
                    for dj in range(vals.shape[1]):
                        i, j = top_i + di, top_j + dj
                        if 1 <= i <= grid.shape[0] \
                                and 1 <= j <= grid.shape[1]:
                            grid[i - 1, j - 1] = vals[di, dj]
                            inb[di, dj] = 1
                return inb
            grid_g, rows, cols, res, origin, lo = geom(f)
            inb = np.zeros(vals.shape[:2])
            for di in range(vals.shape[0]):
                y = corner[0, 1] + (vals.shape[0] - di
                                    - 0.5) / res
                for dj in range(vals.shape[1]):
                    x = corner[0, 0] + (dj + 0.5) / res
                    ij, valid = to_grid(
                        f, np.array([[x, y]]), frame)
                    if valid[0]:
                        ii = ij[0].astype(int)
                        grid[ii[0] - 1, ii[1] - 1] = \
                            vals[di, dj]
                        inb[di, dj] = 1
            return inb
        pts = corner
        ij, valid = to_grid(f, pts, frame)
        flat = vals.reshape(len(pts), -1) \
            if vals.size > len(pts) else vals.ravel()
        if np.any(valid):
            ii = ij[valid].astype(int)
            if flat.ndim == 2:
                grid[ii[:, 0] - 1, ii[:, 1] - 1] = \
                    flat[valid].reshape(
                        int(np.sum(valid)),
                        *grid.shape[2:])
            else:
                if flat.size == 1:
                    flat = np.full(len(pts), flat[0])
                grid[ii[:, 0] - 1, ii[:, 1] - 1] = \
                    flat[valid]
        return valid.astype(float).reshape(-1, 1)

    def signed_field(f):
        from scipy import ndimage as _ndi
        grid = np.asarray(f["Grid538"], dtype=float)
        res = fscalar(f, "Resolution", 1.0)
        occ = grid != 0
        if not np.any(occ):
            return np.full(grid.shape, np.inf)
        if np.all(occ):
            return np.full(grid.shape, -np.inf)
        d_free = _ndi.distance_transform_edt(~occ)
        d_occ = _ndi.distance_transform_edt(occ)
        return (d_free - d_occ) / res

    def bilinear(field, f, pts, frame):
        grid, rows, cols, res, origin, lo = geom(f)
        xy = pts.astype(float)
        if frame == "world":
            xy = xy - lo
        # fractional centre coordinates
        fx = (xy[:, 0] - origin[0]) * res - 0.5
        fy_from_bottom = (xy[:, 1] - origin[1]) * res - 0.5
        fr = (rows - 1) - fy_from_bottom
        valid = (fx >= -0.5) & (fx <= cols - 0.5) \
            & (fr >= -0.5) & (fr <= rows - 0.5)
        x0 = np.clip(np.floor(fx).astype(int), 0, cols - 1)
        x1 = np.clip(x0 + 1, 0, cols - 1)
        y0 = np.clip(np.floor(fr).astype(int), 0, rows - 1)
        y1 = np.clip(y0 + 1, 0, rows - 1)
        tx = np.clip(fx - np.floor(fx), 0, 1)
        ty = np.clip(fr - np.floor(fr), 0, 1)
        out = (field[y0, x0] * (1 - tx) * (1 - ty)
               + field[y0, x1] * tx * (1 - ty)
               + field[y1, x0] * (1 - tx) * ty
               + field[y1, x1] * tx * ty)
        return out, valid

    def sdm_distance(it, a):
        name = "distance"
        f = fields_of(a[0])
        field = signed_field(f)
        if len(a) == 1:
            return field
        if len(a) >= 3 and text_of(a[2]) is None \
                and arr_of(name, a[2], "mapSize").size == 2 \
                and points2(name, a[1]).shape[0] == 1:
            frame = frame_of(name, a, 3)
            corner = points2(name, a[1])[0]
            size = arr_of(name, a[2], "mapSize").ravel()
            grid, rows, cols, res, origin, lo = geom(f)
            if frame == "grid":
                top = corner.astype(int)
                out_rows, out_cols = int(size[0]), int(size[1])
                pts = np.array(
                    [[top[0] + di, top[1] + dj]
                     for di in range(out_rows)
                     for dj in range(out_cols)], dtype=float)
                ij, valid = to_grid(f, pts, "grid")
                vals = np.full(len(pts),
                               fscalar(f, "DefaultValue", 0.0))
                if np.any(valid):
                    ii = ij[valid].astype(int)
                    vals[valid] = field[ii[:, 0] - 1,
                                        ii[:, 1] - 1]
                return vals.reshape(out_rows, out_cols)
            out_cols = int(round(size[0] * res))
            out_rows = int(round(size[1] * res))
            xs = corner[0] + (np.arange(out_cols) + 0.5) / res
            ys = corner[1] + (np.arange(out_rows) + 0.5) / res
            pts = np.array([[x, y] for y in ys[::-1]
                            for x in xs])
            vals, valid = bilinear(field, f, pts, frame)
            return vals.reshape(out_rows, out_cols)
        frame = frame_of(name, a, 2)
        if len(a) > 3:
            err(name, "آرگومان اضافی است")
        pts = points2(name, a[1])
        if frame == "grid":
            ij, valid = to_grid(f, pts, "grid")
            vals = np.full(len(pts),
                           fscalar(f, "DefaultValue", 0.0))
            if np.any(valid):
                ii = ij[valid].astype(int)
                vals[valid] = field[ii[:, 0] - 1,
                                    ii[:, 1] - 1]
        elif f.get("InterpolationMethod", "linear") == "none":
            ij, valid = to_grid(f, pts, frame)
            vals = np.full(len(pts),
                           fscalar(f, "DefaultValue", 0.0))
            if np.any(valid):
                ii = ij[valid].astype(int)
                vals[valid] = field[ii[:, 0] - 1,
                                    ii[:, 1] - 1]
        else:
            vals, valid = bilinear(field, f, pts, frame)
            vals = np.where(valid, vals,
                            fscalar(f, "DefaultValue", 0.0))
        return multi_out(it, [vals.reshape(-1, 1),
                              valid.astype(float).reshape(
                                  -1, 1)])

    def gradient541(it, a):
        if a and cls_of(a[0]) == "signedDistanceMap":
            name = "gradient"
            f = fields_of(a[0])
            field = signed_field(f)
            res = fscalar(f, "Resolution", 1.0)
            if f.get("InterpolationMethod",
                     "linear") == "none":
                grad = np.full(field.shape + (2,), np.nan)
            else:
                drow, dcol = np.gradient(field)
                grad = np.stack([dcol * res, -drow * res],
                                axis=2)
            if len(a) == 1:
                return grad
            if len(a) >= 3 and text_of(a[2]) is None \
                    and arr_of(name, a[2],
                               "mapSize").size == 2 \
                    and points2(name, a[1]).shape[0] == 1:
                frame = frame_of(name, a, 3)
                corner = points2(name, a[1])[0]
                size = arr_of(name, a[2],
                              "mapSize").ravel()
                grid, rows, cols, r, origin, lo = geom(f)
                if frame == "grid":
                    top = corner.astype(int)
                    out_rows, out_cols = int(size[0]), \
                        int(size[1])
                    pts = np.array(
                        [[top[0] + di, top[1] + dj]
                         for di in range(out_rows)
                         for dj in range(out_cols)],
                        dtype=float)
                    ij, valid = to_grid(f, pts, "grid")
                else:
                    out_cols = int(round(size[0] * r))
                    out_rows = int(round(size[1] * r))
                    xs = corner[0] + (np.arange(out_cols)
                                      + 0.5) / r
                    ys = corner[1] + (np.arange(out_rows)
                                      + 0.5) / r
                    pts = np.array([[x, y] for y in ys[::-1]
                                    for x in xs])
                    ij, valid = to_grid(f, pts, frame)
                out = np.full((len(pts), 2), np.nan)
                if np.any(valid):
                    ii = ij[valid].astype(int)
                    out[valid] = grad[ii[:, 0] - 1,
                                      ii[:, 1] - 1]
                return out.reshape(out_rows, out_cols, 2)
            frame = frame_of(name, a, 2)
            pts = points2(name, a[1])
            ij, valid = to_grid(f, pts, frame)
            out = np.full((len(pts), 2), np.nan)
            if np.any(valid):
                ii = ij[valid].astype(int)
                out[valid] = grad[ii[:, 0] - 1,
                                  ii[:, 1] - 1]
            return out.reshape(len(pts), 1, 2)
        return ORIG["gradient"](it, a)

    def closest_boundary(it, a):
        name = "closestBoundary"
        if len(a) < 2 or cls_of(a[0]) != "signedDistanceMap":
            err(name, "closestBoundary(sdm,xy) می‌خواهد")
        f = fields_of(a[0])
        frame = frame_of(name, a, 2)
        pts = points2(name, a[1])
        grid = np.asarray(f["Grid538"], dtype=float)
        occ_ij = np.argwhere(grid != 0) + 1
        if len(occ_ij) == 0:
            err(name, "سلول اشغال‌شده‌ای نیست")
        centres = grid_centers(f, occ_ij.astype(float),
                               "world")
        query = pts
        if frame == "local":
            query = pts + fnum(f, "LocalOriginInWorld",
                               [0, 0]).ravel()[:2]
        elif frame == "grid":
            query = grid_centers(f, pts, "world")
        out = np.zeros((len(pts), 1, 2))
        for n, q in enumerate(query):
            # distance from query cell centre (documented)
            ij, valid = to_grid(f, q.reshape(1, 2), "world")
            centre = grid_centers(f, ij, "world")[0] \
                if valid[0] else q
            d = np.linalg.norm(centres - centre, axis=1)
            out[n, 0] = centres[int(np.argmin(d))]
        return out

    # ---------- occupancy accessors dispatch ----------------
    def get_occupancy541(it, a):
        if a and cls_of(a[0]) == "occupancyMap3D":
            name = "getOccupancy"
            f = fields_of(a[0])
            if len(a) < 2:
                err(name, "getOccupancy(map3D,xyz) می‌خواهد")
            pts = points3(name, a[1])
            vals = voxel_get(f, pts)
            return multi_out(it, [vals.reshape(-1, 1),
                                  np.ones((len(pts), 1))])
        if a and cls_of(a[0]) in LAYER_MAPS + (
                "multiLayerMap",):
            if len(a) == 1:
                return layer_data(fields_of(a[0])) \
                    if cls_of(a[0]) != "multiLayerMap" \
                    else get_map_data(it, a)
            return get_map_data(it, a)
        return ORIG["getOccupancy"](it, a)

    def set_occupancy541(it, a):
        if a and cls_of(a[0]) == "occupancyMap3D":
            name = "setOccupancy"
            if len(a) < 3:
                err(name, "setOccupancy(map3D,xyz,occval) "
                    "می‌خواهد")
            f = fields_of(a[0])
            pts = points3(name, a[1])
            vals = finite(name, arr_of(name, a[2], "occval"),
                          "occval").ravel()
            if np.any((vals < 0) | (vals > 1)):
                err(name, "occval در [0,1] باشد")
            if vals.size == 1:
                vals = np.full(len(pts), vals[0])
            if vals.size != len(pts):
                err(name, "occval اسکالر یا هم‌طول xyz باشد")
            voxel_set(f, pts, vals)
            return np.ones((len(pts), 1))
        if a and cls_of(a[0]) in LAYER_MAPS:
            return set_map_data(it, a)
        return ORIG["setOccupancy"](it, a)

    def check_occupancy541(it, a):
        if a and cls_of(a[0]) == "occupancyMap3D":
            name = "checkOccupancy"
            if len(a) < 2:
                err(name, "checkOccupancy(map3D,xyz) می‌خواهد")
            f = fields_of(a[0])
            pts = points3(name, a[1])
            vals = voxel_get(f, pts)
            free_t = fscalar(f, "FreeThreshold", 0.2)
            occ_t = fscalar(f, "OccupiedThreshold", 0.65)
            out = np.where(vals < free_t, 0.0,
                           np.where(vals > occ_t, 1.0, -1.0))
            return out.reshape(-1, 1)
        if a and cls_of(a[0]) in LAYER_MAPS:
            name = "checkOccupancy"
            f = fields_of(a[0])
            frame = frame_of(name, a, 2)
            pts = points2(name, a[1])
            ij, valid = to_grid(f, pts, frame)
            out = np.full(len(pts), -1.0)
            if np.any(valid):
                ii = ij[valid].astype(int)
                grid = np.asarray(f["Grid538"], dtype=float)
                vals = grid[ii[:, 0] - 1, ii[:, 1] - 1]
                if vals.ndim > 1:
                    vals = vals[:, 0]
                out[valid] = np.where(vals != 0, 1.0, 0.0)
            return out.reshape(-1, 1)
        return ORIG["checkOccupancy"](it, a)

    def inflate541(it, a):
        if a and cls_of(a[0]) == "occupancyMap3D":
            name = "inflate"
            if len(a) < 2:
                err(name, "inflate(map3D,radius) می‌خواهد")
            f = fields_of(a[0])
            radius = scalar(name, a[1], "radius")
            if radius < 0:
                err(name, "radius نامنفی باشد")
            res = fscalar(f, "Resolution", 1.0)
            occ_t = fscalar(f, "OccupiedThreshold", 0.65)
            keys = f["VoxelKeys541"].astype(np.int64)
            vals = f["VoxelVals541"].ravel()
            occ_keys = keys[vals > occ_t]
            reach = int(math.ceil(radius * res))
            new_pts, new_vals = [], []
            for k in occ_keys:
                for di in range(-reach, reach + 1):
                    for dj in range(-reach, reach + 1):
                        for dk in range(-reach, reach + 1):
                            if math.sqrt(di * di + dj * dj
                                         + dk * dk) \
                                    <= radius * res + 1e-9:
                                centre = (k + np.array(
                                    [di, dj, dk]) + 0.5) / res
                                new_pts.append(centre)
                                new_vals.append(0.999)
            if new_pts:
                pts = np.array(new_pts)
                cur = voxel_get(f, pts)
                voxel_set(f, pts,
                          np.maximum(cur, np.array(new_vals)))
            return np.zeros((0, 0))
        return ORIG["inflate"](it, a)

    def occupancy_matrix541(it, a):
        if a and cls_of(a[0]) in LAYER_MAPS:
            return layer_data(fields_of(a[0]))
        if a and cls_of(a[0]) == "occupancyMap3D":
            err("occupancyMatrix",
                "برای occupancyMap3D مستند نیست")
        return ORIG["occupancyMatrix"](it, a)

    def conversion541(orig_name):
        def fn(it, a):
            if a and cls_of(a[0]) in LAYER_MAPS + (
                    "multiLayerMap",):
                name = orig_name
                f = fields_of(a[0])
                if cls_of(a[0]) == "multiLayerMap":
                    sync_layers(f)
                pts = points2(name, a[1])
                if orig_name in ("world2grid", "local2grid"):
                    frame = "world" if orig_name \
                        == "world2grid" else "local"
                    ij, valid = to_grid(f, pts, frame)
                    return multi_out(it, [ij, valid.astype(
                        float).reshape(-1, 1)])
                if orig_name in ("grid2world", "grid2local"):
                    frame = "world" if orig_name \
                        == "grid2world" else "local"
                    return grid_centers(f, pts, frame)
                lo = fnum(f, "LocalOriginInWorld",
                          [0, 0]).ravel()[:2]
                if orig_name == "world2local":
                    return pts - lo
                return pts + lo
            return ORIG[orig_name](it, a)
        return fn

    # ---------- D3: rays and updates ------------------------
    def ray_cells(f, start_xy, end_xy):
        """Grid cells along segment (world coords), DDA on
        cell indices; returns list of (i,j) 1-based in order,
        clipped to map, without duplicates."""
        grid, rows, cols, res, origin, lo = geom(f)
        length = float(np.linalg.norm(end_xy - start_xy))
        steps = max(1, int(math.ceil(length * res * 4)))
        cells = []
        for s in range(steps + 1):
            pt = start_xy + (end_xy - start_xy) * (s / steps)
            ij, valid = to_grid(f, pt.reshape(1, 2), "world")
            if valid[0]:
                cell = (int(ij[0, 0]), int(ij[0, 1]))
                if not cells or cells[-1] != cell:
                    cells.append(cell)
        return cells

    def raycast_fn(it, a):
        name = "raycast"
        if len(a) < 3 or cls_of(a[0]) not in MAPS:
            err(name, "raycast(map,sensorPos,point) می‌خواهد")
        f = fields_of(a[0])
        sensor = points2(name, a[1])
        point = points2(name, a[2])
        if sensor.shape[0] != 1 or point.shape[0] != 1:
            err(name, "sensorPos و point هر یک 1-by-2 باشند")
        cells = ray_cells(f, sensor[0], point[0])
        if not cells:
            return multi_out(it, [np.zeros((0, 2)),
                                  np.zeros((0, 2))])
        end = np.array([cells[-1]], dtype=float)
        mid = np.array(cells[:-1], dtype=float).reshape(-1, 2)
        return multi_out(it, [end, mid])

    def ray_intersection(it, a):
        name = "rayIntersection"
        if not a:
            err(name, "rayIntersection(map,...) می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "occupancyMap3D":
            if len(a) < 4:
                err(name, "rayIntersection(map3D,pose,"
                    "directions,maxrange) می‌خواهد")
            pose = finite(name, arr_of(name, a[1], "pose"),
                          "pose").ravel()
            if pose.size != 7:
                err(name, "pose بردار [x y z qw qx qy qz] باشد")
            dirs = points3(name, a[2], "directions")
            maxrange = scalar(name, a[3], "maxrange",
                              positive=True)
            res = fscalar(f, "Resolution", 1.0)
            occ_t = fscalar(f, "OccupiedThreshold", 0.65)
            origin = pose[:3]
            pts_out = np.zeros((len(dirs), 3))
            hit = np.zeros((len(dirs), 1))
            for n, d in enumerate(dirs):
                norm = np.linalg.norm(d)
                if norm == 0:
                    err(name, "directions ناصفر باشند")
                d = d / norm
                steps = max(1, int(math.ceil(
                    maxrange * res * 4)))
                found = None
                for s in range(1, steps + 1):
                    dist = maxrange * s / steps
                    pt = origin + d * dist
                    if voxel_get(f, pt.reshape(1, 3))[0] \
                            > occ_t:
                        found = pt
                        break
                if found is None:
                    pts_out[n] = origin + d * maxrange
                else:
                    pts_out[n] = found
                    hit[n] = 1
            return multi_out(it, [pts_out, hit])
        if cls in MAPS:
            if len(a) < 4:
                err(name, "rayIntersection(map,pose,angles,"
                    "maxrange) می‌خواهد")
            pose = finite(name, arr_of(name, a[1], "pose"),
                          "pose").ravel()
            if pose.size != 3:
                err(name, "pose بردار [x y theta] باشد")
            angles = finite(name, arr_of(name, a[2],
                                         "angles"),
                            "angles").ravel()
            maxrange = scalar(name, a[3], "maxrange",
                              positive=True)
            grid, rows, cols, res, origin, lo = geom(f)
            pts_out = np.zeros((len(angles), 2))
            hit = np.zeros((len(angles), 1))
            for n, ang in enumerate(angles):
                d = np.array([math.cos(pose[2] + ang),
                              math.sin(pose[2] + ang)])
                steps = max(1, int(math.ceil(
                    maxrange * res * 4)))
                found = None
                for s in range(1, steps + 1):
                    dist = maxrange * s / steps
                    pt = pose[:2] + d * dist
                    ij, valid = to_grid(
                        f, pt.reshape(1, 2), "world")
                    if valid[0]:
                        i, j = int(ij[0, 0]) - 1, \
                            int(ij[0, 1]) - 1
                        if cell_free(f, cls, i, j) is False:
                            found = pt
                            break
                if found is None:
                    pts_out[n] = pose[:2] + d * maxrange
                else:
                    pts_out[n] = found
                    hit[n] = 1
            return multi_out(it, [pts_out, hit])
        err(name, "ورودی نخست نقشه باشد")

    def update_cells_logodds(f, cells, obs):
        grid = f["Grid538"]
        sat = fnum(f, "ProbabilitySaturation",
                   [0.001, 0.999]).ravel()[:2]
        for (i, j), o in zip(cells, obs):
            grid[i - 1, j - 1] = float(logodds_update(
                grid[i - 1, j - 1], o, sat))

    def update_occupancy(it, a):
        name = "updateOccupancy"
        if len(a) < 3:
            err(name, "updateOccupancy(map,xy,pvalues) "
                "می‌خواهد")
        cls = cls_of(a[0])
        f = fields_of(a[0])
        if cls == "occupancyMap3D":
            pts = points3(name, a[1])
            vals = finite(name, arr_of(name, a[2],
                                       "pvalues"),
                          "pvalues").ravel()
            if np.any((vals < 0) | (vals > 1)):
                err(name, "pvalues در [0,1] باشند")
            if vals.size == 1:
                vals = np.full(len(pts), vals[0])
            if vals.size != len(pts):
                err(name, "pvalues هم‌طول xyz باشد")
            sat = fnum(f, "ProbabilitySaturation",
                       [0.001, 0.999]).ravel()[:2]
            cur = voxel_get(f, pts)
            voxel_set(f, pts, logodds_update(cur, vals, sat))
            return np.ones((len(pts), 1))
        if cls == "binaryOccupancyMap":
            err(name, "updateOccupancy برای occupancyMap "
                "مستند است، نه نقشهٔ دودویی")
        if cls != "occupancyMap":
            err(name, "ورودی نخست occupancyMap باشد")
        frame = frame_of(name, a, 3)
        if len(a) > 4:
            err(name, "آرگومان اضافی است")
        pts = points2(name, a[1])
        vals = finite(name, arr_of(name, a[2], "pvalues"),
                      "pvalues").ravel()
        if np.any((vals < 0) | (vals > 1)):
            err(name, "pvalues در [0,1] باشند")
        if vals.size == 1:
            vals = np.full(len(pts), vals[0])
        if vals.size != len(pts):
            err(name, "pvalues هم‌طول xy باشد")
        ij, valid = to_grid(f, pts, frame)
        cells = [(int(ij[k, 0]), int(ij[k, 1]))
                 for k in range(len(pts)) if valid[k]]
        update_cells_logodds(f, cells, vals[valid])
        return valid.astype(float).reshape(-1, 1)

    def insert_ray_cells(f, start, end, occupied_end,
                         inv_model):
        cells = ray_cells(f, start, end)
        if not cells:
            return
        if occupied_end:
            update_cells_logodds(
                f, cells[:-1],
                [inv_model[0]] * (len(cells) - 1))
            update_cells_logodds(f, cells[-1:],
                                 [inv_model[1]])
        else:
            update_cells_logodds(
                f, cells, [inv_model[0]] * len(cells))

    def scan_ranges_angles(name, v):
        f = fields_of(v)
        if f is not None and f.get("LidarScanClass") \
                == "lidarScan":
            return (np.asarray(f["Ranges"], dtype=float)
                    .ravel(),
                    np.asarray(f["Angles"], dtype=float)
                    .ravel())
        return None

    def insert_ray(it, a):
        name = "insertRay"
        if len(a) < 3 or cls_of(a[0]) != "occupancyMap":
            err(name, "insertRay(map,pose,scan,maxrange) "
                "می‌خواهد")
        f = fields_of(a[0])
        inv_model = [0.4, 0.7]
        args = list(a[1:])
        # trailing invModel: 2-vector after required args
        pose = finite(name, arr_of(name, args[0], "pose"),
                      "pose").ravel()
        if pose.size == 3 and len(args) >= 2:
            scan = scan_ranges_angles(name, args[1])
            if scan is not None:
                if len(args) < 3:
                    err(name, "maxrange می‌خواهد")
                ranges, angles = scan
                maxrange = scalar(name, args[2], "maxrange",
                                  positive=True)
                if len(args) > 3:
                    inv = finite(name, arr_of(
                        name, args[3], "invModel"),
                        "invModel").ravel()
                    if inv.size != 2:
                        err(name, "invModel دو عضوی باشد")
                    inv_model = [float(inv[0]), float(inv[1])]
                for r, ang in zip(ranges, angles):
                    if not np.isfinite(r):
                        continue
                    d = np.array([
                        math.cos(pose[2] + ang),
                        math.sin(pose[2] + ang)])
                    if r < maxrange:
                        insert_ray_cells(
                            f, pose[:2], pose[:2] + r * d,
                            True, inv_model)
                    else:
                        insert_ray_cells(
                            f, pose[:2],
                            pose[:2] + maxrange * d,
                            False, inv_model)
                return np.zeros((0, 0))
            if len(args) >= 4:
                ranges = arr_of(name, args[1],
                                "ranges").ravel()
                angles = arr_of(name, args[2],
                                "angles").ravel()
                maxrange = scalar(name, args[3], "maxrange",
                                  positive=True)
                if len(args) > 4:
                    inv = finite(name, arr_of(
                        name, args[4], "invModel"),
                        "invModel").ravel()
                    if inv.size != 2:
                        err(name, "invModel دو عضوی باشد")
                    inv_model = [float(inv[0]), float(inv[1])]
                if ranges.size != angles.size:
                    err(name, "ranges و angles هم‌طول باشند")
                for r, ang in zip(ranges, angles):
                    if not np.isfinite(r):
                        continue
                    d = np.array([
                        math.cos(pose[2] + ang),
                        math.sin(pose[2] + ang)])
                    if r < maxrange:
                        insert_ray_cells(
                            f, pose[:2], pose[:2] + r * d,
                            True, inv_model)
                    else:
                        insert_ray_cells(
                            f, pose[:2],
                            pose[:2] + maxrange * d,
                            False, inv_model)
                return np.zeros((0, 0))
        # insertRay(map,startpt,endpoints)
        start = points2(name, args[0], "startpt")
        if start.shape[0] != 1:
            err(name, "startpt یک نقطه باشد")
        endpoints = points2(name, args[1], "endpoints")
        if len(args) > 2:
            inv = finite(name, arr_of(name, args[2],
                                      "invModel"),
                         "invModel").ravel()
            if inv.size != 2:
                err(name, "invModel دو عضوی باشد")
            inv_model = [float(inv[0]), float(inv[1])]
        for end in endpoints:
            insert_ray_cells(f, start[0], end, True,
                             inv_model)
        return np.zeros((0, 0))

    def build_map(it, a):
        name = "buildMap"
        if len(a) < 4:
            err(name, "buildMap(scans,poses,mapResolution,"
                "maxRange) می‌خواهد")
        pos, opts = split_nv(name, list(a),
                             ["MapWidth", "MapHeight"])
        if len(pos) != 4:
            err(name, "buildMap(scans,poses,mapResolution,"
                "maxRange) می‌خواهد")
        scans = cell_items(pos[0])
        if scans is None:
            scans = [pos[0]]
        poses = finite(name, arr_of(name, pos[1], "poses"),
                       "poses")
        if poses.shape[1] != 3 or poses.shape[0] \
                != len(scans):
            err(name, "poses ماتریس n-by-3 هم‌شمار scans باشد")
        res = scalar(name, pos[2], "mapResolution",
                     positive=True)
        maxrange = scalar(name, pos[3], "maxRange",
                          positive=True)
        endpoints = [poses[:, :2]]
        for scan, pose in zip(scans, poses):
            ra = scan_ranges_angles(name, scan)
            if ra is None:
                err(name, "scans آرایهٔ سلولی lidarScan باشد")
            ranges, angles = ra
            ok = np.isfinite(ranges) & (ranges < maxrange)
            if np.any(ok):
                endpoints.append(np.column_stack([
                    pose[0] + ranges[ok] * np.cos(
                        pose[2] + angles[ok]),
                    pose[1] + ranges[ok] * np.sin(
                        pose[2] + angles[ok])]))
        all_pts = np.vstack(endpoints)
        if "MapWidth" in opts and "MapHeight" in opts:
            width = scalar(name, opts["MapWidth"],
                           "MapWidth", positive=True)
            height = scalar(name, opts["MapHeight"],
                            "MapHeight", positive=True)
            origin = [0.0, 0.0]
        else:
            lo = np.floor(all_pts.min(axis=0))
            hi = np.ceil(all_pts.max(axis=0))
            origin = [float(lo[0]), float(lo[1])]
            width = max(float(hi[0] - lo[0]), 1.0 / res)
            height = max(float(hi[1] - lo[1]), 1.0 / res)
        cols = int(math.ceil(width * res - 1e-9))
        rows = int(math.ceil(height * res - 1e-9))
        obj = make_grid_map(
            "occupancyMap", np.full((rows, cols), 0.5), res,
            origin, [0.0, 0.0], 0.5,
            [("FreeThreshold", np.array([[0.2]])),
             ("OccupiedThreshold", np.array([[0.65]])),
             ("ProbabilitySaturation",
              np.array([[0.001, 0.999]]))])
        for scan, pose in zip(scans, poses):
            insert_ray(it, [obj, pose.reshape(1, 3), scan,
                            np.array([[maxrange]])])
        return obj

    def quat_rotate(q, pts):
        q = np.asarray(q, dtype=float)
        q = q / np.linalg.norm(q)
        w, x, y, z = q
        rot = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w),
             2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
             2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w),
             1 - 2 * (x * x + y * y)]])
        return pts @ rot.T

    def insert_point_cloud(it, a):
        name = "insertPointCloud"
        if len(a) < 4 or cls_of(a[0]) != "occupancyMap3D":
            err(name, "insertPointCloud(map3D,pose,points,"
                "maxrange) می‌خواهد")
        f = fields_of(a[0])
        pose = finite(name, arr_of(name, a[1], "pose"),
                      "pose").ravel()
        if pose.size != 7:
            err(name, "pose بردار [x y z qw qx qy qz] باشد")
        pts_raw = a[2]
        pf = fields_of(pts_raw)
        if pf is not None and "Location" in pf:
            pts = points3(name, pf["Location"], "points")
        else:
            pts = arr_of(name, pts_raw, "points")
            if pts.shape[1] != 3:
                err(name, "points ماتریس n-by-3 باشد")
        maxrange = scalar(name, a[3], "maxrange",
                          positive=True)
        inv_model = [0.4, 0.7]
        if len(a) > 4:
            inv = finite(name, arr_of(name, a[4],
                                      "invModel"),
                         "invModel").ravel()
            if inv.size != 2:
                err(name, "invModel دو عضوی باشد")
            inv_model = [float(inv[0]), float(inv[1])]
        sat = fnum(f, "ProbabilitySaturation",
                   [0.001, 0.999]).ravel()[:2]
        res = fscalar(f, "Resolution", 1.0)
        world = quat_rotate(pose[3:7], pts) + pose[:3]
        for pt in world:
            if not np.all(np.isfinite(pt)):
                continue
            dist = float(np.linalg.norm(pt - pose[:3]))
            if dist > maxrange or dist == 0:
                continue
            steps = max(1, int(math.ceil(dist * res * 2)))
            free_pts = np.array([
                pose[:3] + (pt - pose[:3]) * (s / steps)
                for s in range(steps)])
            if len(free_pts):
                cur = voxel_get(f, free_pts)
                voxel_set(f, free_pts, logodds_update(
                    cur, inv_model[0], sat))
            cur = voxel_get(f, pt.reshape(1, 3))
            voxel_set(f, pt.reshape(1, 3), logodds_update(
                cur, inv_model[1], sat))
        return np.zeros((0, 0))

    def sync_with(it, a):
        name = "syncWith"
        if len(a) < 2:
            err(name, "syncWith(localMap,worldMap) می‌خواهد")
        local_cls, world_cls = cls_of(a[0]), cls_of(a[1])
        if local_cls not in MAPS + LAYER_MAPS \
                or world_cls not in MAPS + LAYER_MAPS:
            err(name, "هر دو ورودی نقشه باشند")
        lf, wf = fields_of(a[0]), fields_of(a[1])
        grid, rows, cols, res, origin, lo = geom(lf)
        ij = np.array([[i + 1, j + 1] for i in range(rows)
                       for j in range(cols)], dtype=float)
        centres = grid_centers(lf, ij, "world")
        wij, valid = to_grid(wf, centres, "world")
        src = np.asarray(wf["Grid538"], dtype=float)
        if src.ndim > 2:
            src = src[:, :, 0]
        if np.any(valid):
            ii = wij[valid].astype(int)
            vals = src[ii[:, 0] - 1, ii[:, 1] - 1]
            if local_cls == "binaryOccupancyMap" \
                    or local_cls == "signedDistanceMap":
                if world_cls == "occupancyMap":
                    occ = fscalar(wf, "OccupiedThreshold",
                                  0.65)
                    vals = (vals > occ).astype(float)
                else:
                    vals = (vals != 0).astype(float)
            elif local_cls == "occupancyMap" \
                    and world_cls != "occupancyMap":
                vals = np.where(vals != 0, 0.999, 0.001)
            li = ij[valid].astype(int)
            target = lf["Grid538"]
            if target.ndim > 2:
                target[li[:, 0] - 1, li[:, 1] - 1, 0] = vals
            else:
                target[li[:, 0] - 1, li[:, 1] - 1] = vals
        return valid.astype(float).reshape(rows, cols)

    def move_fn(it, a):
        name = "move"
        if len(a) < 2:
            err(name, "move(map,gridLocation) می‌خواهد")
        cls = cls_of(a[0])
        if cls not in MAPS + LAYER_MAPS:
            err(name, "ورودی نخست نقشه باشد")
        f = fields_of(a[0])
        pos, opts = split_nv(name, list(a[1:]),
                             ["FillValue", "SyncWith"])
        if len(pos) != 1:
            err(name, "move(map,gridLocation) می‌خواهد")
        new_loc = finite(name, arr_of(name, pos[0],
                                      "gridLocation"),
                         "gridLocation").ravel()
        if new_loc.size != 2:
            err(name, "gridLocation بردار دو عضوی باشد")
        grid, rows, cols, res, origin, lo = geom(f)
        old_loc = origin + lo
        shift = new_loc - old_loc
        di = int(round(shift[1] * res))
        dj = int(round(shift[0] * res))
        fill = fscalar(f, "DefaultValue", 0.0)
        if "FillValue" in opts:
            fill = scalar(name, opts["FillValue"],
                          "FillValue")
        moved = np.full_like(np.asarray(grid, dtype=float),
                             fill)
        # data stays at same world location: row index grows
        # by di (map moved up), col index shrinks by dj
        src_i0, src_i1 = max(0, -di), min(rows, rows - di)
        dst_i0 = src_i0 + di
        src_j0, src_j1 = max(0, dj), min(cols, cols + dj)
        dst_j0 = src_j0 - dj
        if src_i1 > src_i0 and src_j1 > src_j0:
            moved[dst_i0:dst_i0 + (src_i1 - src_i0),
                  dst_j0:dst_j0 + (src_j1 - src_j0)] = \
                grid[src_i0:src_i1, src_j0:src_j1]
        grid[:] = moved
        f["GridOriginInLocal"] = np.array(
            [[origin[0] + shift[0], origin[1] + shift[1]]])
        refresh_geom_fields(f)
        if "SyncWith" in opts:
            sync_with(it, [a[0], opts["SyncWith"]])
        return np.zeros((0, 0))

    # ---------- D4: navPath, SE3, sampling ------------------
    def default_space(it):
        return ORIG["stateSpaceSE2"](it, [])

    def nav_path_ctor(it, a):
        name = "navPath"
        if not a:
            space = default_space(it)
            states = np.zeros((0, 3))
            max_states = math.inf
        else:
            if cls_of(a[0]) not in SPACES:
                err(name, "navPath(space) می‌خواهد")
            space = a[0]
            dim = space_dim(fields_of(space))
            states = np.zeros((0, dim))
            max_states = math.inf
            if len(a) >= 2:
                states = states_arg(name, a[1], dim)
            if len(a) >= 3:
                max_states = scalar(name, a[2],
                                    "maxNumStates",
                                    positive=True)
            if len(a) > 3:
                err(name, "آرگومان اضافی است")
        sf = fields_of(space)
        if len(states):
            states = enforce_bounds(cls_of(space), sf,
                                    states)
        if len(states) > max_states:
            states = states[:int(max_states)]
        return make_obj(name, [
            ("StateSpace", space),
            ("States", np.array(states, dtype=float)),
            ("NumStates", np.array([[len(states)]],
                                   dtype=float)),
            ("MaxNumStates", np.array([[max_states]])),
        ])

    def append541(it, a):
        if a and cls_of(a[0]) == "navPath":
            name = "append"
            if len(a) < 2:
                err(name, "append(path,states) می‌خواهد")
            f = fields_of(a[0])
            space = f["StateSpace"]
            dim = space_dim(fields_of(space))
            new = states_arg(name, a[1], dim)
            new = enforce_bounds(cls_of(space),
                                 fields_of(space), new)
            cur = np.asarray(f["States"], dtype=float)
            combined = np.vstack([cur, new]) \
                if len(cur) else np.array(new, dtype=float)
            max_states = fscalar(f, "MaxNumStates",
                                 math.inf)
            if len(combined) > max_states:
                err(name, "شمار حالت‌ها از MaxNumStates "
                    "گذشت")
            states_arr = f["States"]
            states_arr.resize(combined.shape,
                              refcheck=False)
            states_arr[:] = combined
            f["NumStates"][0, 0] = len(combined)
            return np.zeros((0, 0))
        return ORIG["append"](it, a)

    def interpolate541(it, a):
        if a and cls_of(a[0]) == "navPath":
            name = "interpolate"
            if len(a) < 2:
                err(name, "interpolate(path,numStates) "
                    "می‌خواهد")
            f = fields_of(a[0])
            num = scalar(name, a[1], "numStates",
                         positive=True)
            if num != int(num):
                err(name, "numStates صحیح باشد")
            num = int(num)
            states = np.asarray(f["States"], dtype=float)
            if num < len(states):
                err(name, "numStates از NumStates کمتر نباشد")
            if len(states) < 2:
                err(name, "مسیر دست‌کم دو حالت می‌خواهد")
            space = f["StateSpace"]
            sf, scls = fields_of(space), cls_of(space)
            seg = np.array([
                space_distance(scls, sf, states[i],
                               states[i + 1])
                for i in range(len(states) - 1)])
            total = float(np.sum(seg))
            if total == 0:
                out = np.repeat(states[:1], num, axis=0)
            else:
                targets = np.linspace(0, total, num)
                cum = np.concatenate([[0], np.cumsum(seg)])
                out = np.zeros((num, states.shape[1]))
                for n, t in enumerate(targets):
                    i = min(int(np.searchsorted(
                        cum, t, side="right")) - 1,
                        len(seg) - 1)
                    ratio = 0.0 if seg[i] == 0 else \
                        (t - cum[i]) / seg[i]
                    out[n] = space_interpolate(
                        scls, sf, states[i], states[i + 1],
                        float(np.clip(ratio, 0, 1)))
            states_arr = f["States"]
            states_arr.resize(out.shape, refcheck=False)
            states_arr[:] = out
            f["NumStates"][0, 0] = num
            return np.zeros((0, 0))
        if a and cls_of(a[0]) in (
                "stateSpaceDubins", "stateSpaceReedsShepp",
                "stateSpaceSE3"):
            name = "interpolate"
            if len(a) < 4:
                err(name, "interpolate(space,state1,state2,"
                    "ratio) می‌خواهد")
            cls = cls_of(a[0])
            f = fields_of(a[0])
            dim = space_dim(f)
            s1 = states_arg(name, a[1], dim, "state1")
            s2 = states_arg(name, a[2], dim, "state2")
            ratios = finite(name, arr_of(name, a[3],
                                         "ratio"),
                            "ratio").ravel()
            if np.any((ratios < 0) | (ratios > 1)):
                err(name, "ratio در [0,1] باشد")
            n = max(len(s1), len(s2), len(ratios))
            if len(s1) not in (1, n) or len(s2) not in (1, n) \
                    or len(ratios) not in (1, n):
                err(name, "شمار حالت‌ها و ratio سازگار باشند")
            out = np.zeros((n, dim))
            for i in range(n):
                out[i] = space_interpolate(
                    cls, f, s1[min(i, len(s1) - 1)],
                    s2[min(i, len(s2) - 1)],
                    float(ratios[min(i, len(ratios) - 1)]))
            return out
        return ORIG["interpolate"](it, a)

    def se3_ctor(it, a):
        name = "stateSpaceSE3"
        allowed = ["Name", "StateBounds", "WeightXYZ",
                   "WeightQuaternion"]
        pos, opts = split_nv(name, list(a), allowed)
        bounds = np.array(
            [[-100.0, 100.0], [-100.0, 100.0],
             [-100.0, 100.0], [np.inf, np.inf],
             [np.inf, np.inf], [np.inf, np.inf],
             [np.inf, np.inf]])
        if pos:
            if len(pos) > 1:
                err(name, "stateSpaceSE3(bounds) می‌خواهد")
            b = arr_of(name, pos[0], "bounds")
            if b.shape != (7, 2):
                err(name, "bounds ماتریس 7-by-2 باشد")
            bounds = b
        if "StateBounds" in opts:
            b = arr_of(name, opts["StateBounds"],
                       "StateBounds")
            if b.shape != (7, 2):
                err(name, "StateBounds ماتریس 7-by-2 باشد")
            bounds = b
        for k in range(3):
            if not bounds[k, 0] < bounds[k, 1]:
                err(name, "کران‌های xyz صعودی باشند")
        space_name = text_of(opts["Name"]) \
            if "Name" in opts else "SE3"
        wxyz = scalar(name, opts["WeightXYZ"], "WeightXYZ",
                      positive=True) \
            if "WeightXYZ" in opts else 1.0
        wq = scalar(name, opts["WeightQuaternion"],
                    "WeightQuaternion", positive=True) \
            if "WeightQuaternion" in opts else 0.1
        return make_obj(name, [
            ("Name", space_name),
            ("StateBounds", np.array(bounds, dtype=float)),
            ("NumStateVariables", np.array([[7.0]])),
            ("WeightXYZ", np.array([[wxyz]])),
            ("WeightQuaternion", np.array([[wq]])),
        ])

    def enforce541(it, a):
        if a and cls_of(a[0]) == "stateSpaceSE3":
            name = "enforceStateBounds"
            if len(a) < 2:
                err(name, "enforceStateBounds(space,states) "
                    "می‌خواهد")
            states = states_arg(name, a[1], 7)
            return enforce_bounds("stateSpaceSE3",
                                  fields_of(a[0]), states)
        return ORIG["enforceStateBounds"](it, a)

    def sample_one(it, cls, f):
        rng = rng_of(it)
        bounds = space_bounds(f)
        dim = space_dim(f)
        out = np.zeros(dim)
        for k in range(dim):
            lo, hi = bounds[k]
            if cls == "stateSpaceSE3" and k >= 3:
                continue
            if not (np.isfinite(lo) and np.isfinite(hi)):
                err("sampleUniform",
                    "کران متناهی برای نمونه‌برداری می‌خواهد")
            out[k] = rng.uniform(lo, hi)
        if cls == "stateSpaceSE3":
            q = rng.standard_normal(4)
            out[3:7] = q / np.linalg.norm(q)
        return out

    def sample_uniform(it, a):
        name = "sampleUniform"
        if not a or cls_of(a[0]) not in SPACES:
            err(name, "sampleUniform(space) می‌خواهد")
        cls, f = cls_of(a[0]), fields_of(a[0])
        dim = space_dim(f)
        if len(a) == 1:
            return sample_one(it, cls, f).reshape(1, dim)
        if len(a) == 2:
            num = scalar(name, a[1], "numSamples",
                         positive=True)
            return np.array([sample_one(it, cls, f)
                             for _ in range(int(num))])
        if len(a) in (3, 4):
            near = states_arg(name, a[1], dim,
                              "nearState")[0]
            dist = scalar(name, a[2], "dist", positive=True)
            num = int(scalar(name, a[3], "numSamples",
                             positive=True)) \
                if len(a) == 4 else 1
            out = []
            tries = 0
            while len(out) < num and tries < 100000:
                tries += 1
                cand = sample_one(it, cls, f)
                if space_distance(cls, f, near, cand) \
                        <= dist:
                    out.append(cand)
            if len(out) < num:
                err(name, "نمونهٔ نزدیک یافت نشد")
            return np.array(out)
        err(name, "آرگومان اضافی است")

    def sample_gaussian(it, a):
        name = "sampleGaussian"
        if len(a) < 3 or cls_of(a[0]) not in SPACES:
            err(name, "sampleGaussian(space,meanState,"
                "stdDev) می‌خواهد")
        cls, f = cls_of(a[0]), fields_of(a[0])
        dim = space_dim(f)
        mean = states_arg(name, a[1], dim, "meanState")[0]
        std = finite(name, arr_of(name, a[2], "stdDev"),
                     "stdDev").ravel()
        if std.size == 1:
            std = np.full(dim, std[0])
        if std.size != dim or np.any(std < 0):
            err(name, "stdDev اسکالر یا بردار نامنفی باشد")
        num = int(scalar(name, a[3], "numSamples",
                         positive=True)) if len(a) > 3 else 1
        rng = rng_of(it)
        out = mean + rng.standard_normal((num, dim)) * std
        return enforce_bounds(cls, f, out)

    def distance541(it, a):
        if a and cls_of(a[0]) == "signedDistanceMap":
            return sdm_distance(it, a)
        if a and cls_of(a[0]) in SPACES:
            name = "distance"
            if len(a) < 3:
                err(name, "distance(space,states1,states2) "
                    "می‌خواهد")
            cls, f = cls_of(a[0]), fields_of(a[0])
            dim = space_dim(f)
            s1 = states_arg(name, a[1], dim, "states1")
            s2 = states_arg(name, a[2], dim, "states2")
            n = max(len(s1), len(s2))
            if len(s1) not in (1, n) or len(s2) not in (1, n):
                err(name, "شمار حالت‌ها سازگار باشند")
            out = np.array([
                space_distance(cls, f,
                               s1[min(i, len(s1) - 1)],
                               s2[min(i, len(s2) - 1)])
                for i in range(n)])
            return out.reshape(-1, 1)
        return ORIG["distance"](it, a)

    # ---------- D1: validator and planners ------------------
    def validator_ctor(it, a):
        name = "validatorOccupancyMap"
        allowed = ["StateSpace", "Map", "ValidationDistance",
                   "XYIndices"]
        pos, opts = split_nv(name, list(a), allowed)
        space = default_space(it)
        if pos:
            if len(pos) > 1 or cls_of(pos[0]) not in SPACES:
                err(name, "validatorOccupancyMap(stateSpace) "
                    "می‌خواهد")
            space = pos[0]
        if "StateSpace" in opts:
            if cls_of(opts["StateSpace"]) not in SPACES:
                err(name, "StateSpace فضای حالت باشد")
            space = opts["StateSpace"]
        map_obj = ORIG["binaryOccupancyMap"](
            it, [np.array([[10.0]]), np.array([[10.0]])])
        if "Map" in opts:
            if cls_of(opts["Map"]) not in MAPS:
                err(name, "Map نقشهٔ اشغال باشد")
            map_obj = opts["Map"]
        vd = math.inf
        if "ValidationDistance" in opts:
            vd = scalar(name, opts["ValidationDistance"],
                        "ValidationDistance", positive=True)
        xy_idx = np.array([[1.0, 2.0]])
        if "XYIndices" in opts:
            v = finite(name, arr_of(name, opts["XYIndices"],
                                    "XYIndices"),
                       "XYIndices").ravel()
            if v.size != 2:
                err(name, "XYIndices دو عضوی باشد")
            xy_idx = v.reshape(1, 2)
        return make_obj(name, [
            ("StateSpace", space),
            ("Map", map_obj),
            ("ValidationDistance", np.array([[vd]])),
            ("XYIndices", xy_idx),
        ])

    def state_valid(f, states):
        space = f["StateSpace"]
        sf, scls = fields_of(space), cls_of(space)
        bounds = space_bounds(sf)
        map_obj = f["Map"]
        mf, mcls = fields_of(map_obj), cls_of(map_obj)
        idx = fnum(f, "XYIndices", [1, 2]).ravel()[:2]
        ix, iy = int(idx[0]) - 1, int(idx[1]) - 1
        out = np.zeros(len(states), dtype=bool)
        for n, s in enumerate(states):
            ok = True
            for k in range(min(len(s), len(bounds))):
                lo, hi = bounds[k]
                if np.isfinite(lo) and np.isfinite(hi):
                    v = wrap_pi(s[k]) if k == 2 \
                        and scls != "stateSpaceSE3" else s[k]
                    if v < lo or v > hi:
                        ok = False
            if ok:
                pt = np.array([[s[ix], s[iy]]])
                ij, valid = to_grid(mf, pt, "world")
                if not valid[0]:
                    ok = False
                else:
                    i, j = int(ij[0, 0]) - 1, \
                        int(ij[0, 1]) - 1
                    ok = cell_free(mf, mcls, i, j) is True
            out[n] = ok
        return out

    def is_state_valid(it, a):
        name = "isStateValid"
        if len(a) < 2 or cls_of(a[0]) \
                != "validatorOccupancyMap":
            err(name, "isStateValid(validator,states) "
                "می‌خواهد")
        f = fields_of(a[0])
        dim = space_dim(fields_of(f["StateSpace"]))
        states = states_arg(name, a[1], dim)
        return state_valid(f, states).reshape(-1, 1)

    def motion_valid(f, s1, s2):
        space = f["StateSpace"]
        sf, scls = fields_of(space), cls_of(space)
        vd = fscalar(f, "ValidationDistance", math.inf)
        dist = space_distance(scls, sf, s1, s2)
        if np.isfinite(vd) and vd > 0:
            steps = max(1, int(math.ceil(dist / vd)))
        else:
            steps = 1
        last = np.array(s1, dtype=float)
        for s in range(steps + 1):
            state = space_interpolate(scls, sf, s1, s2,
                                      s / steps)
            if not state_valid(f, state.reshape(1, -1))[0]:
                return False, last
            last = state
        return True, np.array(s2, dtype=float)

    def is_motion_valid(it, a):
        name = "isMotionValid"
        if len(a) < 3 or cls_of(a[0]) \
                != "validatorOccupancyMap":
            err(name, "isMotionValid(validator,state1,state2) "
                "می‌خواهد")
        f = fields_of(a[0])
        dim = space_dim(fields_of(f["StateSpace"]))
        s1 = states_arg(name, a[1], dim, "state1")
        s2 = states_arg(name, a[2], dim, "state2")
        n = max(len(s1), len(s2))
        valid = np.zeros((n, 1), dtype=bool)
        last = np.zeros((n, dim))
        for i in range(n):
            ok, lv = motion_valid(
                f, s1[min(i, len(s1) - 1)],
                s2[min(i, len(s2) - 1)])
            valid[i, 0] = ok
            last[i] = lv
        return multi_out(it, [valid, last])

    def planner_rrt_ctor(it, a):
        name = "plannerRRT"
        allowed = ["StateSpace", "StateValidator",
                   "MaxNumTreeNodes", "MaxIterations",
                   "MaxConnectionDistance", "GoalBias",
                   "GoalReachedFcn"]
        pos, opts = split_nv(name, list(a), allowed)
        if len(pos) < 2:
            err(name, "plannerRRT(stateSpace,stateValidator) "
                "می‌خواهد")
        space, validator = pos[0], pos[1]
        if cls_of(space) not in SPACES:
            err(name, "stateSpace فضای حالت باشد")
        if cls_of(validator) != "validatorOccupancyMap":
            err(name, "stateValidator از نوع "
                "validatorOccupancyMap باشد")
        if cls_of(fields_of(validator)["StateSpace"]) \
                != cls_of(space):
            err(name, "فضای حالت validator با planner "
                "هم‌خوان باشد")
        values = {"MaxNumTreeNodes": 1e4,
                  "MaxIterations": 1e4,
                  "MaxConnectionDistance": 0.1,
                  "GoalBias": 0.05}
        for key in values:
            if key in opts:
                values[key] = scalar(name, opts[key], key,
                                     positive=True)
        if values["GoalBias"] > 1:
            err(name, "GoalBias در [0,1] باشد")
        return make_obj(name, [
            ("StateSpace", space),
            ("StateValidator", validator),
            ("MaxNumTreeNodes",
             np.array([[values["MaxNumTreeNodes"]]])),
            ("MaxIterations",
             np.array([[values["MaxIterations"]]])),
            ("MaxConnectionDistance",
             np.array([[values["MaxConnectionDistance"]]])),
            ("GoalBias", np.array([[values["GoalBias"]]])),
            ("GoalReachedFcn",
             opts.get("GoalReachedFcn", np.zeros((0, 0)))),
        ])

    def plan_rrt(it, planner, start, goal):
        name = "plan"
        f = fields_of(planner)
        space = f["StateSpace"]
        sf, scls = fields_of(space), cls_of(space)
        vf = fields_of(f["StateValidator"])
        dim = space_dim(sf)
        start = enforce_bounds(scls, sf,
                               start.reshape(1, dim))[0]
        goal = enforce_bounds(scls, sf,
                              goal.reshape(1, dim))[0]
        max_nodes = int(fscalar(f, "MaxNumTreeNodes", 1e4))
        max_iter = int(fscalar(f, "MaxIterations", 1e4))
        max_conn = fscalar(f, "MaxConnectionDistance", 0.1)
        goal_bias = fscalar(f, "GoalBias", 0.05)
        rng = rng_of(it)
        nodes = [start]
        parents = [-1]
        found = False
        exit_flag = 2
        if not state_valid(vf, start.reshape(1, -1))[0] \
                or not state_valid(vf,
                                   goal.reshape(1, -1))[0]:
            exit_flag = 2
            path_states = np.zeros((0, dim))
            info = struct_of([
                ("IsPathFound", np.array([[False]])),
                ("ExitFlag", np.array([[float(exit_flag)]])),
                ("NumNodes", np.array([[1.0]])),
                ("TreeData", np.column_stack(
                    [np.array(nodes), np.array(parents,
                                               dtype=float)])),
                ("PathCosts", np.zeros((0, 1))),
            ])
            path = nav_path_ctor(it, [space])
            return multi_out(it, [path, info])
        for _ in range(max_iter):
            if len(nodes) >= max_nodes:
                exit_flag = 3
                break
            if rng.random() < goal_bias:
                target = goal
            else:
                target = sample_one(it, scls, sf)
            dists = [space_distance(scls, sf, node, target)
                     for node in nodes]
            nearest = int(np.argmin(dists))
            dist = dists[nearest]
            if dist <= max_conn:
                candidate = target
            else:
                candidate = space_interpolate(
                    scls, sf, nodes[nearest], target,
                    max_conn / dist)
            ok, _ = motion_valid(vf, nodes[nearest],
                                 candidate)
            if not ok:
                continue
            nodes.append(np.array(candidate, dtype=float))
            parents.append(nearest)
            goal_dist = space_distance(scls, sf, candidate,
                                       goal)
            handle = f.get("GoalReachedFcn")
            reached = False
            if handle is not None and not (
                    isinstance(handle, np.ndarray)
                    and handle.size == 0):
                reached = bool(np.asarray(call_handle(
                    it, name, handle,
                    [planner, candidate.reshape(1, dim),
                     goal.reshape(1, dim)]),
                    dtype=float).ravel()[0])
            if reached or goal_dist <= max_conn:
                ok, _ = motion_valid(vf, candidate, goal)
                if ok:
                    if goal_dist > 0:
                        nodes.append(goal)
                        parents.append(len(nodes) - 2)
                    found = True
                    exit_flag = 1
                    break
        if found:
            chain = []
            idx = len(nodes) - 1
            while idx >= 0:
                chain.append(nodes[idx])
                idx = parents[idx]
            path_states = np.array(chain[::-1])
        else:
            path_states = np.zeros((0, dim))
        path = nav_path_ctor(it, [space, path_states])
        costs = np.zeros((max(len(path_states) - 1, 0), 1))
        for i in range(len(costs)):
            costs[i] = space_distance(
                scls, sf, path_states[i], path_states[i + 1])
        info = struct_of([
            ("IsPathFound", np.array([[found]])),
            ("ExitFlag", np.array([[float(exit_flag)]])),
            ("NumNodes", np.array([[float(len(nodes))]])),
            ("TreeData", np.column_stack(
                [np.array(nodes),
                 np.array(parents, dtype=float)])),
            ("PathCosts", costs),
        ])
        return multi_out(it, [path, info])

    def planner_astar_ctor(it, a):
        name = "plannerAStarGrid"
        allowed = ["Map", "GCost", "GCostFcn", "HCost",
                   "HCostFcn", "TieBreaker", "DiagonalSearch"]
        pos, opts = split_nv(name, list(a), allowed)
        if pos:
            if len(pos) > 1 or cls_of(pos[0]) not in MAPS:
                err(name, "plannerAStarGrid(map) می‌خواهد")
            map_obj = pos[0]
        elif "Map" in opts:
            if cls_of(opts["Map"]) not in MAPS:
                err(name, "Map نقشهٔ اشغال باشد")
            map_obj = opts["Map"]
        else:
            map_obj = ORIG["binaryOccupancyMap"](
                it, [np.array([[10.0]]), np.array([[10.0]])])
        values = {"GCost": "Euclidean", "HCost": "Euclidean",
                   "TieBreaker": "off",
                   "DiagonalSearch": "on"}
        for key, choices in (
                ("GCost", ("chebyshev", "euclidean",
                           "euclideansquared", "manhattan")),
                ("HCost", ("chebyshev", "euclidean",
                           "euclideansquared", "manhattan")),
                ("TieBreaker", ("on", "off")),
                ("DiagonalSearch", ("on", "off"))):
            if key in opts:
                t = text_of(opts[key])
                if t is None or t.strip().lower() \
                        not in choices:
                    err(name, f"{key} یکی از {choices} باشد")
                values[key] = t.strip()
                if key in ("GCost", "HCost"):
                    values[key] = next(
                        c for c in ("Chebyshev", "Euclidean",
                                    "EuclideanSquared",
                                    "Manhattan")
                        if c.lower() == t.strip().lower())
                else:
                    values[key] = t.strip().lower()
        return make_obj(name, [
            ("Map", map_obj),
            ("GCost", values["GCost"]),
            ("GCostFcn", opts.get("GCostFcn",
                                  np.zeros((0, 0)))),
            ("HCost", values["HCost"]),
            ("HCostFcn", opts.get("HCostFcn",
                                  np.zeros((0, 0)))),
            ("TieBreaker", values["TieBreaker"]),
            ("DiagonalSearch", values["DiagonalSearch"]),
        ])

    def grid_cost(kind, p, q):
        d = np.abs(np.asarray(q, dtype=float)
                   - np.asarray(p, dtype=float))
        k = kind.lower()
        if k == "chebyshev":
            return float(np.max(d))
        if k == "manhattan":
            return float(np.sum(d))
        if k == "euclideansquared":
            return float(np.sum(d * d))
        return float(np.linalg.norm(d))

    def plan_astar(it, planner, start, goal, frame):
        name = "plan"
        f = fields_of(planner)
        map_obj = f["Map"]
        mf, mcls = fields_of(map_obj), cls_of(map_obj)
        grid, rows, cols, res, origin, lo = geom(mf)
        if frame == "world":
            sij, svalid = to_grid(mf, start.reshape(1, 2),
                                  "world")
            gij, gvalid = to_grid(mf, goal.reshape(1, 2),
                                  "world")
            if not svalid[0] or not gvalid[0]:
                err(name, "start و goal در نقشه باشند")
            start_ij = tuple(sij[0].astype(int))
            goal_ij = tuple(gij[0].astype(int))
        else:
            start_ij = tuple(np.round(start).astype(int))
            goal_ij = tuple(np.round(goal).astype(int))
            for ij in (start_ij, goal_ij):
                if not (1 <= ij[0] <= rows
                        and 1 <= ij[1] <= cols):
                    err(name, "start و goal در نقشه باشند")
        for label, ij in (("start", start_ij),
                          ("goal", goal_ij)):
            if cell_free(mf, mcls, ij[0] - 1, ij[1] - 1) \
                    is not True:
                err(name, f"{label} در سلول آزاد باشد")
        diagonal = str(f.get("DiagonalSearch", "on")) \
            .lower() == "on"
        dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        g_handle = f.get("GCostFcn")
        h_handle = f.get("HCostFcn")

        def has_handle(h):
            return h is not None and not (
                isinstance(h, np.ndarray) and h.size == 0)

        def g_cost(p, q):
            if has_handle(g_handle):
                return float(np.asarray(call_handle(
                    it, name, g_handle,
                    [np.array([p], dtype=float),
                     np.array([q], dtype=float)]),
                    dtype=float).ravel()[0])
            return grid_cost(str(f.get("GCost", "Euclidean")),
                             p, q)

        def h_cost(p):
            if has_handle(h_handle):
                return float(np.asarray(call_handle(
                    it, name, h_handle,
                    [np.array([p], dtype=float),
                     np.array([goal_ij], dtype=float)]),
                    dtype=float).ravel()[0])
            h = grid_cost(str(f.get("HCost", "Euclidean")),
                          p, goal_ij)
            if str(f.get("TieBreaker", "off")).lower() \
                    == "on":
                h *= 1.0 + 1e-6
            return h

        open_heap = [(h_cost(start_ij), 0.0, start_ij)]
        came = {start_ij: None}
        g_score = {start_ij: 0.0}
        explored = 0
        while open_heap:
            _, g, node = heapq.heappop(open_heap)
            if g > g_score.get(node, math.inf) + 1e-12:
                continue
            explored += 1
            if node == goal_ij:
                break
            for di, dj in dirs:
                nxt = (node[0] + di, node[1] + dj)
                if not (1 <= nxt[0] <= rows
                        and 1 <= nxt[1] <= cols):
                    continue
                if cell_free(mf, mcls, nxt[0] - 1,
                             nxt[1] - 1) is not True:
                    continue
                ng = g + g_cost(node, nxt)
                if ng < g_score.get(nxt, math.inf) - 1e-12:
                    g_score[nxt] = ng
                    came[nxt] = node
                    heapq.heappush(
                        open_heap,
                        (ng + h_cost(nxt), ng, nxt))
        if goal_ij not in came:
            path = np.zeros((0, 2))
            cost = math.inf
        else:
            chain = []
            node = goal_ij
            while node is not None:
                chain.append(node)
                node = came[node]
            path = np.array(chain[::-1], dtype=float)
            cost = g_score[goal_ij]
            if frame == "world":
                path = grid_centers(mf, path, "world")
        g_matrix = np.full((rows, cols), np.nan)
        for node, g in g_score.items():
            g_matrix[node[0] - 1, node[1] - 1] = g
        debug = struct_of([
            ("PathCost", np.array([[cost]])),
            ("NumNodesExplored",
             np.array([[float(explored)]])),
            ("GCostMatrix", g_matrix),
        ])
        return multi_out(it, [path, debug])

    def plan_fn(it, a):
        name = "plan"
        if len(a) < 3:
            err(name, "plan(planner,start,goal) می‌خواهد")
        cls = cls_of(a[0])
        if cls == "plannerRRT":
            dim = space_dim(fields_of(
                fields_of(a[0])["StateSpace"]))
            start = states_arg(name, a[1], dim, "start")[0]
            goal = states_arg(name, a[2], dim, "goal")[0]
            return plan_rrt(it, a[0], start, goal)
        if cls == "plannerAStarGrid":
            frame = "grid"
            if len(a) > 3:
                t = text_of(a[3])
                if t is None or t.strip().lower() not in (
                        "world", "grid"):
                    err(name, "قاب 'world' یا 'grid' باشد")
                frame = t.strip().lower()
            start = points2(name, a[1], "start")[0]
            goal = points2(name, a[2], "goal")[0]
            return plan_astar(it, a[0], start, goal, frame)
        err(name, "planner از نوع plannerRRT یا "
            "plannerAStarGrid باشد")

    # ---------- D1: controllers, PRM, sensors ---------------
    def pure_pursuit_ctor(it, a):
        name = "controllerPurePursuit"
        allowed = ["DesiredLinearVelocity",
                   "LookaheadDistance", "MaxCurvature",
                   "Waypoints"]
        pos, opts = split_nv(name, list(a), allowed)
        if pos:
            err(name, "controllerPurePursuit(Name,Value) "
                "می‌خواهد")
        vel = scalar(name, opts["DesiredLinearVelocity"],
                     "DesiredLinearVelocity", positive=True) \
            if "DesiredLinearVelocity" in opts else 0.1
        look = scalar(name, opts["LookaheadDistance"],
                      "LookaheadDistance", positive=True) \
            if "LookaheadDistance" in opts else 1.0
        # MaxCurvature default not extracted from official
        # page; 1.0 carried from legacy MaxAngularVelocity
        # mirror (labelled remainder)
        max_curv = scalar(name, opts["MaxCurvature"],
                          "MaxCurvature", positive=True) \
            if "MaxCurvature" in opts else 1.0
        waypoints = np.zeros((0, 2))
        if "Waypoints" in opts:
            waypoints = points2(name, opts["Waypoints"],
                                "Waypoints")
        return make_obj(name, [
            ("DesiredLinearVelocity", np.array([[vel]])),
            ("LookaheadDistance", np.array([[look]])),
            ("MaxCurvature", np.array([[max_curv]])),
            ("Waypoints", np.array(waypoints, dtype=float)),
            ("LastPose541", np.zeros((1, 3))),
        ])

    def lookahead_point(f, pose):
        waypoints = np.asarray(f["Waypoints"], dtype=float)
        if len(waypoints) == 0:
            err("controllerPurePursuit",
                "Waypoints تنظیم نشده است")
        look = fscalar(f, "LookaheadDistance", 1.0)
        pos = pose[:2]
        best = None
        for i in range(len(waypoints) - 1):
            p, q = waypoints[i], waypoints[i + 1]
            seg = q - p
            length2 = float(np.dot(seg, seg))
            t = 0.0 if length2 == 0 else float(np.clip(
                np.dot(pos - p, seg) / length2, 0, 1))
            closest = p + t * seg
            d = float(np.linalg.norm(pos - closest))
            if best is None or d < best[0]:
                best = (d, i, t, closest)
        if len(waypoints) == 1:
            return waypoints[0]
        # furthest circle intersection ahead of closest point
        _, seg_i, seg_t, _ = best
        chosen = None
        for i in range(seg_i, len(waypoints) - 1):
            p, q = waypoints[i], waypoints[i + 1]
            seg = q - p
            rel = p - pos
            aa = float(np.dot(seg, seg))
            if aa == 0:
                continue
            bb = 2 * float(np.dot(rel, seg))
            cc = float(np.dot(rel, rel)) - look * look
            disc = bb * bb - 4 * aa * cc
            if disc < 0:
                continue
            for t in ((-bb - math.sqrt(disc)) / (2 * aa),
                      (-bb + math.sqrt(disc)) / (2 * aa)):
                if 0 <= t <= 1 and (i > seg_i or t >= seg_t):
                    chosen = p + t * seg
        if chosen is None:
            return waypoints[-1]
        return chosen

    def pure_pursuit_step(it, f, a):
        name = "controllerPurePursuit"
        if len(a) < 1:
            err(name, "step(controller,pose) می‌خواهد")
        pose = finite(name, arr_of(name, a[0], "pose"),
                      "pose").ravel()
        if pose.size != 3:
            err(name, "pose بردار [x y theta] باشد")
        f["LastPose541"][:] = pose
        target = lookahead_point(f, pose)
        delta = target - pose[:2]
        dist = float(np.linalg.norm(delta))
        if dist == 0:
            curvature = 0.0
            vel = 0.0
        else:
            alpha = wrap_pi(math.atan2(delta[1], delta[0])
                            - pose[2])
            curvature = 2.0 * math.sin(alpha) / dist
            max_curv = fscalar(f, "MaxCurvature", 1.0)
            curvature = float(np.clip(curvature,
                                      -max_curv, max_curv))
            vel = fscalar(f, "DesiredLinearVelocity", 0.1)
        return multi_out(it, [np.array([[vel]]),
                              np.array([[curvature]]),
                              target.reshape(1, 2)])

    def vfh_ctor(it, a):
        name = "controllerVFH"
        allowed = ["NumAngularSectors", "DistanceLimits",
                   "RobotRadius", "SafetyDistance",
                   "MinTurningRadius", "TargetDirectionWeight",
                   "CurrentDirectionWeight",
                   "PreviousDirectionWeight",
                   "HistogramThresholds", "UseLidarScan"]
        pos, opts = split_nv(name, list(a), allowed)
        if pos:
            err(name, "controllerVFH(Name,Value) می‌خواهد")
        # defaults from official Simulink-block mirror;
        # exact object-page defaults labelled remainder
        values = {
            "NumAngularSectors": 180.0,
            "RobotRadius": 0.1,
            "SafetyDistance": 0.1,
            "MinTurningRadius": 0.1,
            "TargetDirectionWeight": 5.0,
            "CurrentDirectionWeight": 2.0,
            "PreviousDirectionWeight": 2.0,
        }
        for key in values:
            if key in opts:
                values[key] = scalar(name, opts[key], key,
                                     positive=True)
        dist_limits = np.array([[0.05, 2.0]])
        if "DistanceLimits" in opts:
            v = finite(name, arr_of(name,
                                    opts["DistanceLimits"],
                                    "DistanceLimits"),
                       "DistanceLimits").ravel()
            if v.size != 2 or not (0 <= v[0] < v[1]):
                err(name, "DistanceLimits نامعتبر است")
            dist_limits = v.reshape(1, 2)
        thresholds = np.array([[3.0, 10.0]])
        if "HistogramThresholds" in opts:
            v = finite(name, arr_of(
                name, opts["HistogramThresholds"],
                "HistogramThresholds"),
                "HistogramThresholds").ravel()
            if v.size != 2:
                err(name, "HistogramThresholds دو عضوی باشد")
            thresholds = v.reshape(1, 2)
        use_scan = False
        if "UseLidarScan" in opts:
            v = arr_of(name, opts["UseLidarScan"],
                       "UseLidarScan")
            use_scan = bool(v.ravel()[0] != 0)
        pairs = [(k, np.array([[v]]))
                 for k, v in values.items()]
        pairs += [
            ("DistanceLimits", dist_limits),
            ("HistogramThresholds", thresholds),
            ("UseLidarScan", np.array([[use_scan]])),
            ("PreviousDirection541", np.zeros((1, 1))),
        ]
        return make_obj(name, pairs)

    def vfh_step(it, f, a):
        name = "controllerVFH"
        if len(a) == 2:
            scan = scan_ranges_angles(name, a[0])
            if scan is None:
                err(name, "step(vfh,scan,targetDir) یا "
                    "step(vfh,ranges,angles,targetDir) "
                    "می‌خواهد")
            ranges, angles = scan
            target = scalar(name, a[1], "targetDir")
        elif len(a) >= 3:
            ranges = arr_of(name, a[0], "ranges").ravel()
            angles = arr_of(name, a[1], "angles").ravel()
            target = scalar(name, a[2], "targetDir")
            if ranges.size != angles.size:
                err(name, "ranges و angles هم‌طول باشند")
        else:
            err(name, "step(vfh,ranges,angles,targetDir) "
                "می‌خواهد")
        sectors = int(fscalar(f, "NumAngularSectors", 180))
        limits = fnum(f, "DistanceLimits",
                      [0.05, 2.0]).ravel()[:2]
        density = np.zeros(sectors)
        for r, ang in zip(ranges, angles):
            if not np.isfinite(r) or r < limits[0] \
                    or r > limits[1]:
                continue
            idx = int((wrap_pi(ang) + math.pi)
                      / (2 * math.pi) * sectors) % sectors
            density[idx] += (1.0 - r / limits[1]) ** 2
        # exact MathWorks density scaling not extracted;
        # blocked-sector rule labelled remainder
        blocked = density > 0.1
        centres = -math.pi + (np.arange(sectors) + 0.5) \
            * 2 * math.pi / sectors
        prev = float(f["PreviousDirection541"][0, 0])
        wt = fscalar(f, "TargetDirectionWeight", 5.0)
        wc = fscalar(f, "CurrentDirectionWeight", 2.0)
        wp = fscalar(f, "PreviousDirectionWeight", 2.0)
        best = None
        for i in range(sectors):
            if blocked[i]:
                continue
            cost = wt * abs(wrap_pi(centres[i] - target)) \
                + wc * abs(wrap_pi(centres[i])) \
                + wp * abs(wrap_pi(centres[i] - prev))
            if best is None or cost < best[0]:
                best = (cost, centres[i])
        if best is None:
            return np.array([[np.nan]])
        f["PreviousDirection541"][0, 0] = best[1]
        return np.array([[best[1]]])

    def prm_ctor(it, a):
        name = "mobileRobotPRM"
        allowed = ["Map", "NumNodes", "ConnectionDistance"]
        pos, opts = split_nv(name, list(a), allowed)
        map_obj = np.zeros((0, 0))
        num_nodes = 100.0
        conn = 10.0
        if pos:
            if cls_of(pos[0]) not in MAPS:
                err(name, "mobileRobotPRM(map) می‌خواهد")
            map_obj = pos[0]
            if len(pos) >= 2:
                num_nodes = scalar(name, pos[1], "numnodes",
                                   positive=True)
            if len(pos) > 2:
                err(name, "آرگومان اضافی است")
        if "Map" in opts:
            if cls_of(opts["Map"]) not in MAPS:
                err(name, "Map نقشهٔ اشغال باشد")
            map_obj = opts["Map"]
        if "NumNodes" in opts:
            num_nodes = scalar(name, opts["NumNodes"],
                               "NumNodes", positive=True)
        if "ConnectionDistance" in opts:
            conn = scalar(name, opts["ConnectionDistance"],
                          "ConnectionDistance", positive=True)
        # NumNodes/ConnectionDistance defaults not verified
        # from official page (labelled remainder)
        return make_obj(name, [
            ("Map", map_obj),
            ("NumNodes", np.array([[num_nodes]])),
            ("ConnectionDistance", np.array([[conn]])),
            ("Roadmap541", [None]),
        ])

    def prm_build(it, f):
        map_obj = f["Map"]
        if cls_of(map_obj) not in MAPS:
            err("mobileRobotPRM",
                "Map پیش از استفاده تنظیم شود")
        mf, mcls = fields_of(map_obj), cls_of(map_obj)
        grid, rows, cols, res, origin, lo = geom(mf)
        rng = rng_of(it)
        num = int(fscalar(f, "NumNodes", 100))
        nodes = []
        tries = 0
        while len(nodes) < num and tries < num * 200:
            tries += 1
            pt = np.array([
                rng.uniform(origin[0] + lo[0],
                            origin[0] + lo[0] + cols / res),
                rng.uniform(origin[1] + lo[1],
                            origin[1] + lo[1] + rows / res)])
            ij, valid = to_grid(mf, pt.reshape(1, 2),
                                "world")
            if valid[0] and cell_free(
                    mf, mcls, int(ij[0, 0]) - 1,
                    int(ij[0, 1]) - 1) is True:
                nodes.append(pt)
        conn = fscalar(f, "ConnectionDistance", 10.0)
        edges = [[] for _ in nodes]
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                d = float(np.linalg.norm(nodes[i] - nodes[j]))
                if d <= conn and segment_free(
                        mf, mcls, nodes[i], nodes[j]):
                    edges[i].append((j, d))
                    edges[j].append((i, d))
        f["Roadmap541"][0] = (nodes, edges)
        return nodes, edges

    def update_fn(it, a):
        if a and cls_of(a[0]) == "mobileRobotPRM":
            prm_build(it, fields_of(a[0]))
            return np.zeros((0, 0))
        err("update", "update(prm) می‌خواهد")

    def findpath_fn(it, a):
        name = "findpath"
        if len(a) < 3 or cls_of(a[0]) != "mobileRobotPRM":
            err(name, "findpath(prm,start,goal) می‌خواهد")
        f = fields_of(a[0])
        start = points2(name, a[1], "start")[0]
        goal = points2(name, a[2], "goal")[0]
        if f["Roadmap541"][0] is None:
            nodes, edges = prm_build(it, f)
        else:
            nodes, edges = f["Roadmap541"][0]
        mf = fields_of(f["Map"])
        mcls = cls_of(f["Map"])
        conn = fscalar(f, "ConnectionDistance", 10.0)
        all_nodes = list(nodes) + [start, goal]
        all_edges = [list(e) for e in edges] + [[], []]
        si, gi = len(all_nodes) - 2, len(all_nodes) - 1
        for idx, pt in ((si, start), (gi, goal)):
            for j in range(len(nodes)):
                d = float(np.linalg.norm(pt - nodes[j]))
                if d <= conn and segment_free(
                        mf, mcls, pt, nodes[j]):
                    all_edges[idx].append((j, d))
                    all_edges[j].append((idx, d))
        d_direct = float(np.linalg.norm(start - goal))
        if d_direct <= conn and segment_free(
                mf, mcls, start, goal):
            all_edges[si].append((gi, d_direct))
            all_edges[gi].append((si, d_direct))
        dist = {si: 0.0}
        came = {si: None}
        heap = [(0.0, si)]
        while heap:
            d, node = heapq.heappop(heap)
            if d > dist.get(node, math.inf) + 1e-12:
                continue
            if node == gi:
                break
            for nxt, w in all_edges[node]:
                nd = d + w
                if nd < dist.get(nxt, math.inf) - 1e-12:
                    dist[nxt] = nd
                    came[nxt] = node
                    heapq.heappush(heap, (nd, nxt))
        if gi not in came:
            return np.zeros((0, 2))
        chain = []
        node = gi
        while node is not None:
            chain.append(all_nodes[node])
            node = came[node]
        return np.array(chain[::-1], dtype=float)

    def range_sensor_ctor(it, a):
        name = "rangeSensor"
        allowed = ["Range", "HorizontalAngle",
                   "HorizontalAngleResolution", "RangeNoise",
                   "HorizontalAngleNoise"]
        pos, opts = split_nv(name, list(a), allowed)
        if pos:
            err(name, "rangeSensor(Name,Value) می‌خواهد")
        # defaults not extracted from official page;
        # labelled remainder, tests set properties
        range_limits = np.array([[0.0, 10.0]])
        if "Range" in opts:
            v = finite(name, arr_of(name, opts["Range"],
                                    "Range"), "Range").ravel()
            if v.size != 2 or not (0 <= v[0] < v[1]):
                err(name, "Range نامعتبر است")
            range_limits = v.reshape(1, 2)
        horiz = np.array([[-math.pi / 2, math.pi / 2]])
        if "HorizontalAngle" in opts:
            v = finite(name, arr_of(
                name, opts["HorizontalAngle"],
                "HorizontalAngle"), "HorizontalAngle").ravel()
            if v.size != 2 or not v[0] <= v[1]:
                err(name, "HorizontalAngle نامعتبر است")
            horiz = v.reshape(1, 2)
        resolution = scalar(
            name, opts["HorizontalAngleResolution"],
            "HorizontalAngleResolution", positive=True) \
            if "HorizontalAngleResolution" in opts \
            else math.pi / 180.0
        range_noise = scalar(name, opts["RangeNoise"],
                             "RangeNoise") \
            if "RangeNoise" in opts else 0.0
        angle_noise = scalar(name, opts["HorizontalAngleNoise"],
                             "HorizontalAngleNoise") \
            if "HorizontalAngleNoise" in opts else 0.0
        if range_noise < 0 or angle_noise < 0:
            err(name, "نویز نامنفی باشد")
        num = int(math.floor((horiz[0, 1] - horiz[0, 0])
                             / resolution)) + 1
        return make_obj(name, [
            ("Range", range_limits),
            ("HorizontalAngle", horiz),
            ("HorizontalAngleResolution",
             np.array([[resolution]])),
            ("RangeNoise", np.array([[range_noise]])),
            ("HorizontalAngleNoise",
             np.array([[angle_noise]])),
            ("NumReadings", np.array([[float(num)]])),
        ])

    def range_sensor_step(it, f, a):
        name = "rangeSensor"
        if len(a) < 2:
            err(name, "step(sensor,pose,map) می‌خواهد")
        poses = finite(name, arr_of(name, a[0], "pose"),
                       "pose")
        if poses.shape[1] != 3:
            err(name, "pose ماتریس n-by-3 باشد")
        if cls_of(a[1]) not in MAPS:
            err(name, "map نقشهٔ اشغال باشد")
        mf, mcls = fields_of(a[1]), cls_of(a[1])
        grid, rows, cols, res, origin, lo = geom(mf)
        limits = fnum(f, "Range", [0, 10]).ravel()[:2]
        horiz = fnum(f, "HorizontalAngle",
                     [-math.pi / 2, math.pi / 2]).ravel()[:2]
        resolution = fscalar(f, "HorizontalAngleResolution",
                             math.pi / 180.0)
        angles = np.arange(horiz[0], horiz[1] + 1e-12,
                           resolution)
        rng = rng_of(it)
        angle_noise = fscalar(f, "HorizontalAngleNoise", 0.0)
        range_noise = fscalar(f, "RangeNoise", 0.0)
        ranges = np.full((len(poses), len(angles)),
                         limits[1])
        for n, pose in enumerate(poses):
            for m, ang in enumerate(angles):
                true_ang = ang
                if angle_noise > 0:
                    true_ang += rng.normal(0, angle_noise)
                d = np.array([
                    math.cos(pose[2] + true_ang),
                    math.sin(pose[2] + true_ang)])
                steps = max(1, int(math.ceil(
                    limits[1] * res * 4)))
                found = limits[1]
                for s in range(1, steps + 1):
                    dist = limits[1] * s / steps
                    pt = pose[:2] + d * dist
                    ij, valid = to_grid(
                        mf, pt.reshape(1, 2), "world")
                    if valid[0]:
                        i, j = int(ij[0, 0]) - 1, \
                            int(ij[0, 1]) - 1
                        if cell_free(mf, mcls, i, j) is False:
                            found = dist
                            break
                if found < limits[0]:
                    found = np.nan
                if range_noise > 0 and np.isfinite(found):
                    found += rng.normal(0, range_noise)
                ranges[n, m] = found
        return multi_out(it, [ranges,
                              angles.reshape(-1, 1)])

    def lidar_sensor_ctor(it, a):
        name = "lidarSensor"
        allowed = ["SensorIndex", "HostID", "UpdateRate",
                   "Position", "Orientation", "MaxRange",
                   "RangeAccuracy"]
        pos, opts = split_nv(name, list(a), allowed)
        if pos:
            err(name, "lidarSensor(Name,Value) می‌خواهد")
        values = {"SensorIndex": 1.0, "HostID": 1.0,
                  "UpdateRate": 0.1, "MaxRange": 120.0,
                  "RangeAccuracy": 0.002}
        for key in values:
            if key in opts:
                values[key] = scalar(name, opts[key], key)
        position = np.array([[1.5, 0.0, 1.6]])
        if "Position" in opts:
            v = finite(name, arr_of(name, opts["Position"],
                                    "Position"),
                       "Position").ravel()
            if v.size != 3:
                err(name, "Position سه عضوی باشد")
            position = v.reshape(1, 3)
        orientation = np.zeros((1, 3))
        if "Orientation" in opts:
            v = finite(name, arr_of(name,
                                    opts["Orientation"],
                                    "Orientation"),
                       "Orientation").ravel()
            if v.size != 3:
                err(name, "Orientation سه عضوی باشد")
            orientation = v.reshape(1, 3)
        pairs = [(k, np.array([[v]]))
                 for k, v in values.items()]
        pairs += [("Position", position),
                  ("Orientation", orientation)]
        return make_obj(name, pairs)

    def step541(it, a):
        if a:
            cls = cls_of(a[0])
            f = fields_of(a[0])
            if cls == "controllerPurePursuit":
                return pure_pursuit_step(it, f, list(a[1:]))
            if cls == "controllerVFH":
                return vfh_step(it, f, list(a[1:]))
            if cls == "rangeSensor":
                return range_sensor_step(it, f, list(a[1:]))
            if cls == "lidarSensor":
                err("lidarSensor",
                    "اجرای lidarSensor سناریوی رانندگی "
                    "(drivingScenario) می‌خواهد و در این "
                    "محیط نیست")
        return ORIG["step"](it, a)

    def info541(it, a):
        if a and cls_of(a[0]) == "controllerPurePursuit":
            f = fields_of(a[0])
            pose = np.asarray(f["LastPose541"],
                              dtype=float).ravel()
            target = lookahead_point(f, pose)
            return struct_of([
                ("RobotPose", pose.reshape(1, 3)),
                ("LookaheadPoint", target.reshape(1, 2)),
            ])
        return ORIG["info"](it, a)

    def reset541(it, a):
        if a and cls_of(a[0]) in (
                "controllerPurePursuit", "controllerVFH",
                "rangeSensor", "lidarSensor"):
            f = fields_of(a[0])
            if "LastPose541" in f:
                f["LastPose541"][:] = 0
            if "PreviousDirection541" in f:
                f["PreviousDirection541"][:] = 0
            return np.zeros((0, 0))
        return ORIG["reset"](it, a)

    def release541(it, a):
        if a and cls_of(a[0]) in (
                "controllerPurePursuit", "controllerVFH",
                "rangeSensor", "lidarSensor"):
            return reset541(it, a)
        return ORIG["release"](it, a)

    def get_layer(it, a):
        name = "getLayer"
        if len(a) < 2 or cls_of(a[0]) != "multiLayerMap":
            err(name, "getLayer(map,layerName) می‌خواهد")
        lname = text_of(a[1])
        if lname is None:
            err(name, "نام لایه رشته باشد")
        return layer_by_name(name, fields_of(a[0]), lname)

    # ---------- D7: class semantics -------------------------
    INTERNAL_SUFFIXES = ("538", "541")

    def public_fields(v):
        f = fields_of(v)
        return [k for k in f
                if not k.endswith(INTERNAL_SUFFIXES)]

    def class541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            return cls_of(a[0])
        return ORIG["class"](it, a)

    def isa541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            if len(a) < 2:
                err("isa", "isa(obj,className) می‌خواهد")
            want = text_of(a[1])
            return np.array([[want == cls_of(a[0])]])
        return ORIG["isa"](it, a)

    def isobject541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            return np.array([[True]])
        return ORIG["isobject"](it, a)

    def fieldnames541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            return CellArray([[n] for n in public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            return CellArray([[n] for n in public_fields(a[0])])
        return ORIG["properties"](it, a)

    def copy541(it, a):
        if a and cls_of(a[0]) in NAV_CLASSES:
            return _copy.deepcopy(a[0])
        return ORIG["copy"](it, a)

    # ---------- registration --------------------------------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        S[name] = (fn, ORIG_HELP.get(name, name) + note,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    note = "\nگام ۵۴۱: صورت Navigation Toolbox نیز هست " \
        "(ext_compat541)."
    for _name, _fn in (
            ("binaryOccupancyMap",
             map_ctor541("binaryOccupancyMap")),
            ("occupancyMap", map_ctor541("occupancyMap")),
            ("getOccupancy", get_occupancy541),
            ("setOccupancy", set_occupancy541),
            ("checkOccupancy", check_occupancy541),
            ("inflate", inflate541),
            ("occupancyMatrix", occupancy_matrix541),
            ("world2grid", conversion541("world2grid")),
            ("grid2world", conversion541("grid2world")),
            ("local2grid", conversion541("local2grid")),
            ("grid2local", conversion541("grid2local")),
            ("world2local", conversion541("world2local")),
            ("local2world", conversion541("local2world")),
            ("interpolate", interpolate541),
            ("enforceStateBounds", enforce541),
            ("distance", distance541),
            ("gradient", gradient541),
            ("append", append541),
            ("step", step541),
            ("info", info541),
            ("reset", reset541),
            ("release", release541),
            ("class", class541),
            ("isa", isa541),
            ("isobject", isobject541),
            ("fieldnames", fieldnames541),
            ("properties", properties541),
            ("copy", copy541)):
        override(_name, _fn, note)

    reg("plannerRRT", planner_rrt_ctor,
        "planner = plannerRRT(stateSpace,stateValidator,"
        "Name,Value)\nبرنامه‌ریز RRT؛ plan(planner,start,goal) "
        "مسیر navPath و solutionInfo می‌دهد.\n"
        "مثال: ss=stateSpaceSE2(); sv=validatorOccupancyMap"
        "(ss); p=plannerRRT(ss,sv); s=p.GoalBias", (-1, 1))
    reg("plannerAStarGrid", planner_astar_ctor,
        "planner = plannerAStarGrid(map,Name,Value)\n"
        "برنامه‌ریز A* شبکه‌ای؛ plan(planner,start,goal) و "
        "صورت 'world'.\nمثال: p=plannerAStarGrid(); "
        "path=plan(p,[1 1],[10 10]); s=size(path,1)", (-1, 1))
    reg("validatorOccupancyMap", validator_ctor,
        "validator = validatorOccupancyMap(stateSpace,"
        "Name,Value)\nاعتبارسنج حالت و حرکت روی نقشهٔ اشغال؛ "
        "isStateValid و isMotionValid.\n"
        "مثال: v=validatorOccupancyMap(); "
        "s=isStateValid(v,[1 1 0])", (-1, 1))
    reg("controllerPurePursuit", pure_pursuit_ctor,
        "controller = controllerPurePursuit(Name,Value)\n"
        "کنترل‌کنندهٔ تعقیب نقطهٔ پیش‌نگر؛ اجرا با "
        "step(controller,pose).\n"
        "مثال: pp=controllerPurePursuit(); "
        "pp.Waypoints=[0 0;1 1]; [v,k]=step(pp,[0 0 0]); s=v",
        (-1, 1))
    reg("controllerVFH", vfh_ctor,
        "vfh = controllerVFH(Name,Value)\n"
        "کنترل‌کنندهٔ هیستوگرام میدان برداری؛ اجرا با "
        "step(vfh,ranges,angles,targetDir).\n"
        "مثال: v=controllerVFH(); "
        "s=step(v,10*ones(1,10),linspace(-pi,pi,10),0)",
        (-1, 1))
    reg("mobileRobotPRM", prm_ctor,
        "prm = mobileRobotPRM(map,numnodes)\n"
        "نقشهٔ راه احتمالی؛ findpath(prm,start,goal).\n"
        "مثال: prm=mobileRobotPRM(binaryOccupancyMap(10,10),"
        "20); path=findpath(prm,[1 1],[9 9]); s=size(path,1)",
        (-1, 1))
    reg("rangeSensor", range_sensor_ctor,
        "sensor = rangeSensor(Name,Value)\n"
        "حسگر برد-زاویه روی نقشهٔ اشغال؛ اجرا با "
        "step(sensor,pose,map).\n"
        "مثال: r=rangeSensor('Range',[0 5]); "
        "[ranges,angles]=step(r,[5 5 0],"
        "binaryOccupancyMap(10,10)); s=length(ranges)",
        (-1, 1))
    reg("lidarSensor", lidar_sensor_ctor,
        "sensor = lidarSensor(Name,Value)\n"
        "حسگر لیدار سناریوی رانندگی؛ اجرا سناریو می‌خواهد.\n"
        "مثال: s0=lidarSensor(); s=s0.MaxRange", (-1, 1))
    reg("occupancyMap3D", occupancy3d_ctor,
        "omap = occupancyMap3D(res,Name,Value)\n"
        "نقشهٔ اشغال احتمالی سه‌بعدی؛ getOccupancy و "
        "setOccupancy و insertPointCloud و rayIntersection.\n"
        "مثال: m=occupancyMap3D(1); setOccupancy(m,[1 1 1],"
        "0.9); s=getOccupancy(m,[1 1 1])", (-1, 1))
    reg("signedDistanceMap", signed_distance_ctor,
        "map = signedDistanceMap(width,height,resolution)\n"
        "نقشهٔ فاصلهٔ علامت‌دار؛ distance و gradient و "
        "closestBoundary.\n"
        "مثال: m=signedDistanceMap(10,10); s=distance(m,"
        "[5 5])", (-1, 1))
    reg("mapLayer", map_layer_ctor,
        "map = mapLayer(mapData,Name,Value)\n"
        "لایهٔ نقشهٔ شبکه‌ای چندبعدی؛ getMapData و "
        "setMapData.\n"
        "مثال: m=mapLayer(zeros(5,5)); s=getMapData(m,"
        "[1 1],'grid')", (-1, 1))
    reg("multiLayerMap", multi_layer_ctor,
        "map = multiLayerMap({layer1,layer2})\n"
        "نقشهٔ چندلایه؛ getMapData و setMapData و getLayer.\n"
        "مثال: m=multiLayerMap({mapLayer(zeros(5,5))}); "
        "s=m.NumLayers", (-1, 1))
    reg("raycast", raycast_fn,
        "[endPoints,midPoints] = raycast(map,sensorPos,"
        "point)\nسلول‌های شبکه در امتداد پرتو.\n"
        "مثال: m=occupancyMap(10,10); [e,mid]=raycast(m,"
        "[1 1],[5 5]); s=size(mid,1)", (-1, 2))
    reg("rayIntersection", ray_intersection,
        "[pts,isOccupied] = rayIntersection(map,pose,"
        "angles,maxrange)\nبرخورد پرتوها با سلول‌های اشغال؛ "
        "صورت سه‌بعدی با directions.\n"
        "مثال: m=binaryOccupancyMap(10,10); "
        "[p,h]=rayIntersection(m,[5 5 0],0,5); s=h",
        (-1, 2))
    reg("insertRay", insert_ray,
        "insertRay(map,pose,scan,maxrange)\n"
        "درج مشاهدهٔ لیدار با مدل وارون لگاریتمی؛ صورت‌های "
        "ranges/angles و startpt/endpoints نیز هست.\n"
        "مثال: m=occupancyMap(10,10,20); "
        "insertRay(m,[5 5 0],lidarScan(3*ones(10,1),"
        "linspace(-pi/2,pi/2,10)'),20); "
        "s=getOccupancy(m,[8 5])", (-1, 1))
    reg("updateOccupancy", update_occupancy,
        "updateOccupancy(map,xy,pvalues,frame)\n"
        "به‌روزرسانی احتمال اشغال با فیلتر لگاریتمی.\n"
        "مثال: m=occupancyMap(10,10,10); "
        "updateOccupancy(m,[5 5],0.7); "
        "s=getOccupancy(m,[5 5])", (-1, 1))
    reg("buildMap", build_map,
        "map = buildMap(scans,poses,mapResolution,maxRange)\n"
        "ساخت نقشهٔ اشغال از اسکن‌های لیدار.\n"
        "مثال: scan=lidarScan(3*ones(10,1),"
        "linspace(-pi/2,pi/2,10)'); "
        "m=buildMap({scan},[5 5 0],10,20); s=m.Resolution",
        (-1, 1))
    reg("move", move_fn,
        "move(map,gridLocation,Name,Value)\n"
        "جابه‌جایی نقشه در قاب جهان با FillValue و SyncWith.\n"
        "مثال: m=binaryOccupancyMap(10,10); move(m,[5 0]); "
        "s=m.GridLocationInWorld(1)", (-1, 1))
    reg("syncWith", sync_with,
        "syncWith(localMap,worldMap)\n"
        "همگام‌سازی ناحیهٔ هم‌پوشان نقشهٔ محلی با نقشهٔ جهان.\n"
        "مثال: a=binaryOccupancyMap(10,10); "
        "b=binaryOccupancyMap(10,10); setOccupancy(b,[5 5],1);"
        " syncWith(a,b); s=getOccupancy(a,[5 5])", (-1, 1))
    reg("navPath", nav_path_ctor,
        "path = navPath(space,states,maxNumStates)\n"
        "مسیر حالت‌ها در فضای حالت؛ append و interpolate.\n"
        "مثال: p=navPath(stateSpaceSE2()); "
        "append(p,[0 0 0;1 1 0]); s=p.NumStates", (-1, 1))
    reg("stateSpaceSE3", se3_ctor,
        "space = stateSpaceSE3(bounds)\n"
        "فضای حالت SE(3) با بردار [x y z qw qx qy qz].\n"
        "مثال: ss=stateSpaceSE3(); s=ss.NumStateVariables",
        (-1, 1))
    reg("sampleUniform", sample_uniform,
        "state = sampleUniform(space,numSamples)\n"
        "نمونهٔ یکنواخت از فضای حالت؛ صورت nearState/dist "
        "نیز هست.\n"
        "مثال: rng(1); s=sampleUniform(stateSpaceSE2()); "
        "s=size(s,2)", (-1, 1))
    reg("sampleGaussian", sample_gaussian,
        "state = sampleGaussian(space,meanState,stdDev,"
        "numSamples)\nنمونهٔ گاوسی پیرامون حالت میانگین.\n"
        "مثال: rng(1); s=sampleGaussian(stateSpaceSE2(),"
        "[0 0 0],0.1); s=size(s,2)", (-1, 1))
    reg("plan", plan_fn,
        "path = plan(planner,start,goal)\n"
        "برنامه‌ریزی با plannerRRT یا plannerAStarGrid.\n"
        "مثال: p=plannerAStarGrid(); "
        "path=plan(p,[1 1],[10 10]); s=size(path,1)",
        (-1, 2))
    reg("isStateValid", is_state_valid,
        "isValid = isStateValid(validator,states)\n"
        "اعتبار حالت‌ها روی نقشهٔ اشغال.\n"
        "مثال: v=validatorOccupancyMap(); "
        "s=isStateValid(v,[1 1 0])", (-1, 1))
    reg("isMotionValid", is_motion_valid,
        "[isValid,lastValid] = isMotionValid(validator,"
        "state1,state2)\nاعتبار حرکت میان دو حالت.\n"
        "مثال: v=validatorOccupancyMap(); "
        "[ok,last]=isMotionValid(v,[1 1 0],[2 2 0]); s=ok",
        (-1, 2))
    reg("findpath", findpath_fn,
        "path = findpath(prm,start,goal)\n"
        "مسیر روی نقشهٔ راه احتمالی mobileRobotPRM.\n"
        "مثال: prm=mobileRobotPRM(binaryOccupancyMap(10,10),"
        "20); path=findpath(prm,[1 1],[9 9]); "
        "s=size(path,1)", (-1, 1))
    reg("update", update_fn,
        "update(prm)\nبازسازی نقشهٔ راه mobileRobotPRM.\n"
        "مثال: prm=mobileRobotPRM(binaryOccupancyMap(10,10),"
        "20); update(prm); s=prm.NumNodes", (-1, 1))
    reg("getMapData", get_map_data,
        "data = getMapData(map,xy,frame)\n"
        "خواندن دادهٔ لایهٔ نقشه؛ صورت چندلایه با نام لایه.\n"
        "مثال: m=mapLayer(ones(5,5)); s=getMapData(m,"
        "[1 1],'grid')", (-1, 1))
    reg("setMapData", set_map_data,
        "inBounds = setMapData(map,xy,values,frame)\n"
        "نوشتن دادهٔ لایهٔ نقشه.\n"
        "مثال: m=mapLayer(zeros(5,5)); "
        "setMapData(m,[1 1],2,'grid'); s=getMapData(m,"
        "[1 1],'grid')", (-1, 1))
    reg("closestBoundary", closest_boundary,
        "boundary = closestBoundary(sdm,xy)\n"
        "نزدیک‌ترین سلول مرزی اشغال در signedDistanceMap.\n"
        "مثال: m=signedDistanceMap([0 0 1;0 0 1;0 0 1]); "
        "b=closestBoundary(m,[1 2]); s=b(1,1,1)", (-1, 1))
    reg("insertPointCloud", insert_point_cloud,
        "insertPointCloud(map3D,pose,points,maxrange)\n"
        "درج ابر نقطه در occupancyMap3D با مدل وارون.\n"
        "مثال: m=occupancyMap3D(1); "
        "insertPointCloud(m,[0 0 0 1 0 0 0],[2 0 0],5); "
        "s=getOccupancy(m,[2 0 0])", (-1, 1))
    reg("getLayer", get_layer,
        "layer = getLayer(map,layerName)\n"
        "لایهٔ نام‌دار از multiLayerMap.\n"
        "مثال: m=multiLayerMap({mapLayer(zeros(5,5),"
        "'LayerName','a')}); l=getLayer(m,'a'); "
        "s=class(l)", (-1, 1))
    return S
