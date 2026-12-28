"""Plan-2 step 269 (Lane 1): geometry defects D1, D2 and D12.

Closes the classes catalogued in ext_fuzz266.py by overriding
polyshape / polyarea / pdist2 (ext_compat* may override; every
form the fuzz proved exact delegates to the captured original,
which for polyarea/pdist2 is the step-266 override).  Witnesses
are the MathWorks reference contracts:

- D1: NaN-separated boundaries are classified by nesting under
  the default 'auto' orientation -- a boundary inside a solid
  region is a hole whichever way it is wound, the next one in
  is an island again.  polyshape([0 4 4 0 nan 1 2 2 1],
  [0 0 4 4 nan 1 1 2 2]) is Area 15, NumRegions 1, NumHoles 1
  (was 17 / 2 / no NumHoles field); polyarea of the same input
  is 15 (was 17).  Disjoint boundaries stay solid (17, 2, 0).
- D2: polyshape() is the empty shape (Area 0, Vertices 0x2);
  cell boundaries polyshape({x1,x2},{y1,y2}); name-value
  'KeepCollinearPoints' (default false removes collinear
  vertices), 'Simplify' (default true resolves intersections
  and improper nesting by even-odd face selection over the
  segment arrangement -- the documented bowtie
  P=[0 0;1 1;1 0;0 1;0 0] simplifies to Area 0.5, 2 regions,
  7 vertices; 'Simplify',false leaves the vertices, Area 0 by
  signed cancellation, 1 region, 4 vertices) and
  'SolidBoundaryOrientation' ('auto'/'cw'/'ccw', the latter two
  classifying faces by winding sign).  NumHoles is added to
  every polyshape value this module or the wrapped shape
  producers (polyunion, addboundary, regions, ...) return.
- D12: pdist2 'Smallest'/'Largest' name-value: K distances per
  observation in Y, ascending/descending, [D,I] indices into X,
  K>MX returns MX rows; with or without a metric and with a
  DistParameter.  Ties keep the lower X index first; NaN
  distances sort as in MATLAB sort (last ascending, first
  descending).

Left catalogued, not faked: polyarea of intersecting
NaN-separated boundaries (delegates to the original), the
simplify() object function and the rest of the D15 remainder,
addboundary cell/name-value forms.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    EPS = 1e-12

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def nout_of(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    # ------------------------------------------------------ geometry core
    def signed_area(pts):
        s = 0.0
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            s += x1 * y2 - x2 * y1
        return 0.5 * s

    def clean_loop(pts, name):
        out = []
        for p in pts:
            if not out or abs(p[0] - out[-1][0]) > EPS or \
                    abs(p[1] - out[-1][1]) > EPS:
                out.append((float(p[0]), float(p[1])))
        while len(out) > 1 and abs(out[0][0] - out[-1][0]) <= EPS \
                and abs(out[0][1] - out[-1][1]) <= EPS:
            out.pop()
        if len(out) < 3:
            err(name, "هر مرز دست‌کم 3 رأس متمایز می‌خواهد")
        return out

    def on_segment(pt, a, b):
        cross = (pt[0] - a[0]) * (b[1] - a[1]) - \
            (pt[1] - a[1]) * (b[0] - a[0])
        if abs(cross) > 1e-9 * max(1.0, math.hypot(b[0] - a[0],
                                                  b[1] - a[1])):
            return False
        return min(a[0], b[0]) - 1e-9 <= pt[0] <= max(a[0], b[0]) + 1e-9 \
            and min(a[1], b[1]) - 1e-9 <= pt[1] <= max(a[1], b[1]) + 1e-9

    def winding(pt, loops):
        """(winding number, ray-crossing parity) over all loops."""
        wn, crossings = 0, 0
        x, y = pt
        for pts in loops:
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if y1 <= y:
                    if y2 > y and (x2 - x1) * (y - y1) - \
                            (x - x1) * (y2 - y1) > 0:
                        wn += 1
                elif y2 <= y and (x2 - x1) * (y - y1) - \
                        (x - x1) * (y2 - y1) < 0:
                    wn -= 1
                if (y1 > y) != (y2 > y):
                    xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                    if xin > x:
                        crossings += 1
        return wn, crossings

    def inside(pt, loops, mode):
        wn, crossings = winding(pt, loops)
        if mode == "ccw":
            return wn > 0
        if mode == "cw":
            return wn < 0
        return crossings % 2 == 1  # auto: even-odd by nesting

    def seg_crossing(p, p2, q, q2):
        rx, ry = p2[0] - p[0], p2[1] - p[1]
        sx, sy = q2[0] - q[0], q2[1] - q[1]
        den = rx * sy - ry * sx
        if abs(den) < EPS:
            return None
        t = ((q[0] - p[0]) * sy - (q[1] - p[1]) * sx) / den
        u = ((q[0] - p[0]) * ry - (q[1] - p[1]) * rx) / den
        if EPS < t < 1 - EPS and EPS < u < 1 - EPS:
            return (p[0] + t * rx, p[1] + t * ry)
        return None

    def loops_intersect(loops):
        segs = []
        for li, pts in enumerate(loops):
            for i in range(len(pts)):
                segs.append((li, i, pts[i], pts[(i + 1) % len(pts)]))
        for a in range(len(segs)):
            la, ia, p, p2 = segs[a]
            for b in range(a + 1, len(segs)):
                lb, ib, q, q2 = segs[b]
                if la == lb and (abs(ia - ib) <= 1 or
                                 {ia, ib} == {0, len(loops[la]) - 1}):
                    continue
                if seg_crossing(p, p2, q, q2) is not None or \
                        on_segment(q, p, p2) or on_segment(p, q, q2):
                    return True
        return False

    def strip_collinear(pts):
        pts = list(pts)
        changed = True
        while changed and len(pts) > 3:
            changed = False
            for i in range(len(pts)):
                a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
                cross = (b[0] - a[0]) * (c[1] - b[1]) - \
                    (b[1] - a[1]) * (c[0] - b[0])
                dot = (b[0] - a[0]) * (c[0] - b[0]) + \
                    (b[1] - a[1]) * (c[1] - b[1])
                scale = max(1.0, math.hypot(b[0] - a[0], b[1] - a[1])
                            * math.hypot(c[0] - b[0], c[1] - b[1]))
                if abs(cross) <= 1e-12 * scale and dot > 0:
                    del pts[i]
                    changed = True
                    break
        return pts

    def depths(loops):
        """Nesting depth of each loop (non-intersecting input)."""
        out = []
        for i, pts in enumerate(loops):
            d = 0
            for j, other in enumerate(loops):
                if i != j and winding(pts[0], [other])[1] % 2 == 1:
                    d += 1
            out.append(d)
        return out

    def arrange(loops, mode, keep_collinear):
        """Boundary loops of the selected faces of the segment
        arrangement (solid CCW positive, hole CW negative)."""
        segs = []
        for pts in loops:
            for i in range(len(pts)):
                segs.append((pts[i], pts[(i + 1) % len(pts)]))
        splits = [[s[0], s[1]] for s in segs]
        for i, (a, b) in enumerate(segs):
            for j, (c, d) in enumerate(segs):
                if i == j:
                    continue
                hit = seg_crossing(a, b, c, d)
                if hit is not None:
                    splits[i].append(hit)
                for pt in (c, d):
                    if on_segment(pt, a, b):
                        splits[i].append(pt)
        scale = max(1.0, max(max(abs(p[0]), abs(p[1]))
                             for s in segs for p in s))
        snap = 1e-9 * scale

        def key(p):
            return (round(p[0] / snap), round(p[1] / snap))

        verts, edges = {}, set()
        for (a, b), pts in zip(segs, splits):
            dx, dy = b[0] - a[0], b[1] - a[1]
            l2 = dx * dx + dy * dy
            if l2 == 0:
                continue
            ordered = sorted(pts, key=lambda p: ((p[0] - a[0]) * dx
                                                 + (p[1] - a[1]) * dy)
                             / l2)
            for p, q in zip(ordered, ordered[1:]):
                kp, kq = key(p), key(q)
                if kp == kq:
                    continue
                verts.setdefault(kp, p)
                verts.setdefault(kq, q)
                edges.add((min(kp, kq), max(kp, kq)))
        atomic = [(verts[u], verts[v]) for u, v in edges]
        directed = []
        for u, v in sorted(edges):
            a, b = verts[u], verts[v]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
            dmin = length
            for c, d in atomic:
                if on_segment((mx, my), c, d):
                    continue
                vx, vy = d[0] - c[0], d[1] - c[1]
                t = max(0.0, min(1.0, ((mx - c[0]) * vx
                                       + (my - c[1]) * vy)
                                 / max(vx * vx + vy * vy, EPS)))
                dmin = min(dmin, math.hypot(mx - c[0] - t * vx,
                                            my - c[1] - t * vy))
            off = min(length, dmin) / 4.0
            left = inside((mx + off * nx, my + off * ny), loops, mode)
            right = inside((mx - off * nx, my - off * ny), loops, mode)
            if left and not right:
                directed.append((u, v))
            elif right and not left:
                directed.append((v, u))
        nxt_of = {}
        for u, v in directed:
            nxt_of.setdefault(u, []).append(v)
        out, used = [], set()
        for e in directed:
            if e in used:
                continue
            loop, cur = [], e
            while cur not in used:
                used.add(cur)
                loop.append(verts[cur[0]])
                if cur[1] == e[0] and len(loop) >= 3:
                    break  # closed at a pinch vertex: one region
                cands = [w for w in nxt_of.get(cur[1], [])
                         if (cur[1], w) not in used]
                if not cands:
                    break
                if len(cands) > 1:
                    # pinch vertex: keep the face on the left --
                    # next outgoing edge clockwise from the
                    # reverse of the incoming direction
                    a, b = verts[cur[0]], verts[cur[1]]
                    rev = math.atan2(a[1] - b[1], a[0] - b[0])

                    def turn(w, b=b, rev=rev):
                        ang = math.atan2(verts[w][1] - b[1],
                                         verts[w][0] - b[0])
                        delta = (rev - ang) % (2 * math.pi)
                        return delta if delta > 0 else 2 * math.pi
                    w = min(cands, key=turn)
                else:
                    w = cands[0]
                cur = (cur[1], w)
            if len(loop) >= 3 and abs(signed_area(loop)) > EPS:
                out.append(loop)
        if not keep_collinear:
            out = [strip_collinear(p) for p in out]
        return out

    def simplify_loops(loops, mode, keep_collinear):
        # identical duplicate boundaries cancel under even-odd;
        # simplification removes duplicates instead
        if mode == "auto":
            seen, uniq = set(), []
            for pts in loops:
                keys = [tuple(p) for p in pts]
                rots = {tuple(keys[i:] + keys[:i])
                        for i in range(len(keys))}
                rev = keys[::-1]
                rots |= {tuple(rev[i:] + rev[:i])
                         for i in range(len(rev))}
                if rots & seen:
                    continue
                seen |= rots
                uniq.append(pts)
            loops = uniq
        if mode == "auto" and not loops_intersect(loops):
            out = []
            for pts, d in zip(loops, depths(loops)):
                area = signed_area(pts)
                per = sum(math.hypot(pts[(i + 1) % len(pts)][0]
                                     - pts[i][0],
                                     pts[(i + 1) % len(pts)][1]
                                     - pts[i][1])
                          for i in range(len(pts)))
                if abs(area) <= 1e-15 * per * per:
                    continue  # degenerate (collinear) boundary
                solid = d % 2 == 0
                if (area > 0) != solid:
                    pts = pts[::-1]
                out.append(pts if keep_collinear
                           else strip_collinear(pts))
            return out
        return arrange(loops, mode, keep_collinear)

    # ------------------------------------------------------ shape values
    def make_shape(loops, area=None, nreg=None, nholes=None,
                   centroid=None):
        rows, per = [], 0.0
        cx = cy = 0.0
        signed = 0.0
        for pts in loops:
            a = signed_area(pts)
            signed += a
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                per += math.hypot(x2 - x1, y2 - y1)
                cr = x1 * y2 - x2 * y1
                cx += (x1 + x2) * cr
                cy += (y1 + y2) * cr
            if rows:
                rows.append([np.nan, np.nan])
            rows.extend([list(p) for p in pts])
        if area is None:
            area = abs(signed)
        if nreg is None:
            nreg = sum(1 for p in loops if signed_area(p) > 0)
        if nholes is None:
            nholes = sum(1 for p in loops if signed_area(p) < 0)
        if centroid is None:
            centroid = (np.array([[cx / (6 * signed),
                                   cy / (6 * signed)]])
                        if abs(signed) > EPS
                        else np.array([[np.nan, np.nan]]))
        verts = np.array(rows, dtype=float) if rows else np.empty((0, 2))
        return StructArray(
            ["Vertices", "Area", "Perimeter", "NumRegions",
             "NumHoles", "Centroid"],
            [[{"Vertices": verts,
               "Area": np.array([[float(area)]]),
               "Perimeter": np.array([[per]]),
               "NumRegions": np.array([[float(nreg)]]),
               "NumHoles": np.array([[float(nholes)]]),
               "Centroid": centroid}]])

    def is_shape(v):
        return isinstance(v, StructArray) and "Vertices" in v.fields

    def add_numholes(shape):
        if not is_shape(shape) or "NumHoles" in shape.fields:
            return shape
        data = []
        for row in shape.data:
            new_row = []
            for elem in row:
                elem = dict(elem)
                V = np.asarray(elem["Vertices"], dtype=float)
                loops, cur = [], []
                for r in list(V) + [[np.nan, np.nan]]:
                    if np.isnan(r).any():
                        if cur:
                            loops.append(cur)
                            cur = []
                    else:
                        cur.append((float(r[0]), float(r[1])))
                elem["NumHoles"] = np.array(
                    [[float(sum(1 for p in loops
                                if signed_area(p) < 0))]])
                new_row.append(elem)
            data.append(new_row)
        return StructArray(shape.fields + ["NumHoles"], data)

    # ------------------------------------------------------ input parsing
    def numeric(name, v):
        if text_of(v) is not None or isinstance(v, CellArray):
            return None
        try:
            a = H["as_array"](v)
        except EvalError:
            return None
        if not isinstance(a, np.ndarray):
            return None
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, "مختصات باید حقیقی باشند")
            a = a.real
        return np.asarray(a, dtype=float)

    def split_nan(name, xs, ys):
        loops, cur = [], []
        for x, y in zip(xs, ys):
            if math.isnan(x) or math.isnan(y):
                if cur:
                    loops.append(clean_loop(cur, name))
                    cur = []
            elif math.isinf(x) or math.isinf(y):
                err(name, "رأس‌ها باید متناهی باشند "
                          "(NaN فقط جداکنندهٔ مرزهاست)")
            else:
                cur.append((x, y))
        if cur:
            loops.append(clean_loop(cur, name))
        return loops

    def vector(name, v):
        a = numeric(name, v)
        if a is None or a.ndim != 2 or min(a.shape) != 1:
            err(name, "x و y باید بردار باشند")
        return a.ravel()

    def parse_loops(name, pos):
        if len(pos) == 0:
            return []
        if len(pos) == 1:
            V = numeric(name, pos[0])
            if V is None or V.ndim != 2 or V.shape[1] != 2:
                err(name, "ماتریس رأس‌ها باید Nx2 باشد (هر سطر [x y])")
            if V.shape[0] == 0:
                return []
            return split_nan(name, V[:, 0], V[:, 1])
        if len(pos) == 2:
            if isinstance(pos[0], CellArray) or \
                    isinstance(pos[1], CellArray):
                if not (isinstance(pos[0], CellArray)
                        and isinstance(pos[1], CellArray)):
                    err(name, "مرزهای سلولی: هر دو ورودی باید سلول باشند")
                xs = [c for row in pos[0].data for c in row]
                ys = [c for row in pos[1].data for c in row]
                if len(xs) != len(ys):
                    err(name, "شمار مرزهای x و y برابر نیست")
                loops = []
                for cx, cy in zip(xs, ys):
                    x, y = vector(name, cx), vector(name, cy)
                    if len(x) != len(y):
                        err(name, "x و y هر مرز باید هم‌اندازه باشند")
                    loops.extend(split_nan(name, x, y))
                return loops
            x, y = vector(name, pos[0]), vector(name, pos[1])
            if len(x) != len(y):
                err(name, "x و y باید هم‌اندازه باشند")
            if len(x) == 0:
                err(name, "x و y دست‌کم 3 عنصر می‌خواهند")
            return split_nan(name, x, y)
        err(name, "polyshape() یا polyshape(x, y) یا polyshape(P) "
                  "یا polyshape({x1,x2}, {y1,y2})")

    def bool_option(name, opt, v):
        a = numeric(name, v)
        if a is None or a.size != 1 or float(a.ravel()[0]) not in (0.0, 1.0):
            err(name, f"مقدار '{opt}' باید منطقی (true/false) باشد")
        return bool(a.ravel()[0])

    # ------------------------------------------------------ polyshape D1/D2
    def polyshape(it, a):
        a = list(a)
        split = next((i for i, v in enumerate(a)
                      if text_of(v) is not None), len(a))
        pos, rest = a[:split], a[split:]
        keep_collinear, simplify, mode = False, True, "auto"
        while rest:
            opt = text_of(rest[0])
            if opt is None or len(rest) < 2:
                err("polyshape", "گزینه‌ها نام-مقدارند: "
                                 "'Simplify', false")
            key = opt.strip().lower()
            if key == "keepcollinearpoints":
                keep_collinear = bool_option(
                    "polyshape", opt, rest[1])
            elif key == "simplify":
                simplify = bool_option("polyshape", opt, rest[1])
            elif key == "solidboundaryorientation":
                val = text_of(rest[1])
                if val is None or val.strip().lower() not in (
                        "auto", "cw", "ccw"):
                    err("polyshape",
                        "'SolidBoundaryOrientation' باید 'auto' یا "
                        "'cw' یا 'ccw' باشد")
                mode = val.strip().lower()
            else:
                err("polyshape", f"گزینهٔ '{opt}' شناخته نیست")
            rest = rest[2:]
        loops = parse_loops("polyshape", pos)
        if not loops:
            return make_shape([])
        if simplify:
            return make_shape(simplify_loops(loops, mode,
                                             keep_collinear))
        # Simplify=false: vertices unaltered; boundary type by
        # nesting (auto) or orientation (cw/ccw); signed areas
        # of self-intersecting boundaries cancel as documented
        if mode == "auto":
            solid = [d % 2 == 0 for d in depths(loops)]
        else:
            solid = [(signed_area(p) > 0) == (mode == "ccw")
                     for p in loops]
        area, cx, cy = 0.0, 0.0, 0.0
        for pts, is_solid in zip(loops, solid):
            a_loop = signed_area(pts)
            eff = abs(a_loop) if is_solid else -abs(a_loop)
            area += eff
            if abs(a_loop) > EPS:
                lx = ly = 0.0
                for i in range(len(pts)):
                    x1, y1 = pts[i]
                    x2, y2 = pts[(i + 1) % len(pts)]
                    cr = x1 * y2 - x2 * y1
                    lx += (x1 + x2) * cr
                    ly += (y1 + y2) * cr
                cx += lx / (6 * a_loop) * eff
                cy += ly / (6 * a_loop) * eff
        centroid = (np.array([[cx / area, cy / area]])
                    if abs(area) > EPS
                    else np.array([[np.nan, np.nan]]))
        return make_shape(loops, area=area,
                          nreg=sum(solid),
                          nholes=len(solid) - sum(solid),
                          centroid=centroid)

    # ------------------------------------------------------ polyarea D1
    def polyarea(it, a):
        a = list(a)
        loops = None
        if len(a) == 2:
            X, Y = numeric("polyarea", a[0]), numeric("polyarea", a[1])
            if X is not None and Y is not None and X.ndim == 2 \
                    and Y.ndim == 2 and min(X.shape) == 1 \
                    and min(Y.shape) == 1 and X.size == Y.size \
                    and X.size >= 3 and (np.isnan(X).any()
                                         or np.isnan(Y).any()):
                loops = split_nan("polyarea", X.ravel(), Y.ravel())
        elif len(a) == 1 and not is_shape(a[0]):
            V = numeric("polyarea", a[0])
            if V is not None and V.ndim == 2 and V.shape[1] == 2 \
                    and np.isnan(V).any():
                loops = split_nan("polyarea", V[:, 0], V[:, 1])
        if loops is None:
            return ORIG["polyarea"](it, a)
        if len(loops) == 1:
            return np.array([[abs(signed_area(loops[0]))]])
        if loops_intersect(loops):
            # intersecting NaN-separated boundaries: catalogued,
            # the original behaviour stands
            return ORIG["polyarea"](it, a)
        total = 0.0
        for pts, d in zip(loops, depths(loops)):
            total += abs(signed_area(pts)) if d % 2 == 0 \
                else -abs(signed_area(pts))
        return np.array([[total]])

    # ------------------------------------------------------ pdist2 D12
    def pdist2(it, a):
        a = list(a)
        name_value = None
        if len(a) >= 4 and text_of(a[-2]) is not None:
            key = text_of(a[-2]).strip().lower()
            if key in ("smallest", "largest"):
                name_value = key
            elif len(a) >= 5:
                err("pdist2", f"گزینهٔ '{text_of(a[-2])}' شناخته نیست؛ "
                              "'Smallest' یا 'Largest'")
        if name_value is None:
            if nout_of(it) >= 2:
                err("pdist2", "برای خروجی دوم [D, I] باید 'Smallest' "
                              "یا 'Largest' داده شود")
            return ORIG["pdist2"](it, a)
        k_arr = numeric("pdist2", a[-1])
        if k_arr is None or k_arr.size != 1:
            err("pdist2", f"K در '{name_value}' عدد اسکالر می‌خواهد")
        k_val = float(k_arr.ravel()[0])
        if not math.isfinite(k_val) or k_val < 1 \
                or k_val != int(k_val):
            err("pdist2", "K باید عدد صحیح مثبت باشد")
        D = np.asarray(ORIG["pdist2"](it, a[:-2]), dtype=float)
        if D.ndim != 2:
            err("pdist2", "ماتریس فاصله دوبعدی نیست")
        mx, my = D.shape
        k = min(int(k_val), mx)
        out_d = np.empty((k, my))
        out_i = np.empty((k, my))
        for j in range(my):
            col = D[:, j]
            if name_value == "smallest":
                order = sorted(range(mx),
                               key=lambda i: (math.isnan(col[i]),
                                              col[i], i))
            else:
                order = sorted(range(mx),
                               key=lambda i: (not math.isnan(col[i]),
                                              -col[i], i))
            picked = order[:k]
            out_d[:, j] = col[picked]
            out_i[:, j] = [i + 1 for i in picked]
        if nout_of(it) >= 2:
            return multi_out(it, [out_d, out_i])
        return out_d

    # ------------------------------------------- NumHoles on derived shapes
    def wrapped(name):
        orig = ORIG[name]

        def fn(it, a):
            return add_numholes(orig(it, list(a)))
        return fn

    def entry(name, fn, help_text=None, arity=None):
        return (fn, help_text if help_text is not None
                else HELP.get(name, name),
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "هندسهٔ محاسباتی"))

    out = {
        "polyshape": entry(
            "polyshape", polyshape,
            "P = polyshape()  یا  polyshape(x, y)  یا  polyshape(P)  "
            "یا  polyshape({x1,x2}, {y1,y2})\n"
            "شکل چندضلعی با ناحیه‌ها و سوراخ‌ها؛ NaN مرزها را جدا "
            "می‌کند و تودرتویی مرز جامد یا سوراخ بودنش را تعیین "
            "می‌کند. گزینه‌ها: 'Simplify' (پیش‌فرض true: تقاطع‌ها "
            "حل می‌شوند)، 'KeepCollinearPoints' (پیش‌فرض false)، "
            "'SolidBoundaryOrientation' ('auto'/'cw'/'ccw'). "
            "خروجی ساختار Vertices و Area و Perimeter و NumRegions "
            "و NumHoles و Centroid است.\n"
            "مثال: P = polyshape([0 4 4 0 nan 1 2 2 1], "
            "[0 0 4 4 nan 1 1 2 2]); a = P.Area",
            arity=(-1, 1)),
        "polyarea": entry("polyarea", polyarea),
        "pdist2": entry(
            "pdist2", pdist2,
            "D = pdist2(X, Y)  یا  pdist2(X, Y, 'cosine')  یا  "
            "[D, I] = pdist2(X, Y, 'euclidean', 'Smallest', K)\n"
            "فاصلهٔ دوبه‌دو میان سطرهای X و Y؛ با 'Smallest'/'Largest' "
            "برای هر سطر Y، K فاصلهٔ کوچک‌ترین/بزرگ‌ترین به ترتیب "
            "صعودی/نزولی و اندیس‌های متناظر در X برمی‌گردد "
            "(K بزرگ‌تر از شمار سطر X همهٔ سطرها را می‌دهد).\n"
            "مثال: [D, I] = pdist2([0 0; 3 4], [0 0], 'Smallest', 1)",
            arity=(-1, 2)),
    }
    for name in ("polyunion", "polyintersect", "addboundary",
                 "rmboundary", "rmholes", "holes", "regions",
                 "rotate", "scale", "translate", "nsidedpoly"):
        if name in ORIG:
            out[name] = entry(name, wrapped(name))
    return out
