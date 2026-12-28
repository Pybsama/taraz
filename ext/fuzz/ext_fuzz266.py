"""Plan-2 step 266 (Lane 2): computational-geometry differential fuzz.

Inventory: 71 geometry names checked, 28 registered, 43 missing.
fuzz266_scratch.py (seeds 266266/2718/42) fuzzes delaunay (2-D/3-D),
voronoi/voronoin, convhull/convhulln (2/3/4-D), polyshape/polyarea/
area/perimeter/centroid, polyintersect/polyunion, inpolygon,
pdist/squareform/pdist2, rectint, polyxpoly, delaunayTriangulation
and voronoiDiagram against scipy.spatial, closed-form shoelace /
perimeter / centroid, winding-number point-in-polygon, analytic
rectangle/segment intersection and MathWorks contracts, with
order-insensitive comparisons where MATLAB ordering is unspecified.
Before this module: 453 mismatches / 7,910 cases, every one in
classes D1-D15 below.  After: 430/7,910 (23 missing names now
registered).  Exact (0 mismatches) include delaunay simplex sets
2-D/3-D (random and integer grids) and total area, voronoi finite
segments, voronoin vertices/cells, convhull closed CCW polygon and
area, convhulln facets/volume/surface/centroid in 2/3/4-D,
polyshape area/perimeter/centroid for simple CW/CCW/closed input,
polyarea, rectangle boolean areas, inpolygon values incl. NaN-ring
holes, pdist values for 8 of 9 metrics plus minkowski, squareform
roundtrips, pdist2, rectint incl. NaN pairs, polyxpoly, and the
local delaunayTriangulation/voronoiDiagram contracts (cells tile
the box).  An ext_fuzz module cannot override an existing name
(loader raises; only ext_compat* may), so D1-D14 are catalogued
for the coordinator; the missing-name subset with an exact
contract is fixed here (D15).

Defect classes (minimal repro, expected, actual):
D1. NaN-separated hole counted as solid region (12 cases):
    polyshape([0 4 4 0 nan 1 2 2 1],[0 0 4 4 nan 1 1 2 2]) has
    Area 17 and NumRegions 2; MathWorks: the inner boundary is a
    hole, Area 15, NumRegions 1, NumHoles 1 (either orientation).
    polyarea of the same input likewise 17, not 15.  Two disjoint
    regions are exact (17, 2 regions).
D2. polyshape constructor forms (12): bowtie
    polyshape([0 2 0 2],[0 0 2 2]) errors "self-intersecting"
    (MathWorks simplifies to two triangles, Area 2, 2 regions);
    polyshape() errors (empty shape, Area 0); cell boundaries
    polyshape({x1,x2},{y1,y2}) error; name-value options
    ('KeepCollinearPoints',true / 'Simplify',false) error.
D3. polyarea matrix form (6): polyarea([0 0;1 2;1 2;0 0],
    [0 0;0 0;1 1;1 1]) returns 1.5 (vertices flattened); MathWorks
    treats each column as a polygon and returns [1 2].
    polyarea([0 1],[0 1]) errors; MathWorks returns 0.
D4. centroid two-output form (90): [x,y] = centroid(polyshape(
    [0 2 2 0],[0 0 1 1])) errors "centroid has 1 output";
    MathWorks returns x=1, y=0.5.  The local 1-output [x y] form
    is exact.
D5. inpolygon shape/edge forms (12): row query returns 3x1 and
    matrix query 4x1 (MathWorks preserves query shape); NaN/Inf
    query point errors (MathWorks: in=false, on=false); empty
    query errors (MathWorks: empty logical).
D6. Qhull degenerate handling (15): duplicate points error in
    delaunay/convhull/voronoin (MathWorks/Qhull triangulates the
    unique points); collinear sites error in voronoi/voronoin
    (MathWorks defines strip cells).  Collinear delaunay/convhull
    and NaN/Inf coordinates correctly error.
D7. Documented option arguments (9): delaunay(x,y,{'QJ'}),
    convhull(P,'Simplify',false) (collinear hull points kept)
    and convhulln(P,{'Qt'}) all error.
D8. pdist 'jaccard' on non-binary data (135): pdist([1 2;1 3],
    'jaccard') returns 0 (boolean-support intersection);
    MathWorks counts nonzero coordinates that differ: 1/2.
    Binary data is exact.
D9. pdist degenerate/NaN (89): cosine/correlation of a zero or
    constant row errors (MathWorks: NaN distance); NaN in X
    errors (MathWorks: NaN propagates to affected distances).
D10. pdist metrics/forms (9): 'seuclidean' and 'mahalanobis'
    are unknown metrics; pdist of a single row errors
    (MathWorks: empty 1x0).
D11. squareform forms (9): asymmetric matrix silently returns
    its upper triangle (MathWorks errors); squareform(Z,
    'tovector') / squareform(d,'tomatrix') force forms error.
D12. pdist2 'Smallest'/'Largest' name-value (3):
    [D,I] = pdist2(X,Y,'euclidean','Smallest',1) errors.
D13. rectint empty operand (3): rectint(zeros(0,4),[0 0 1 1])
    errors; MathWorks returns 0x1.
D14. Object signature divergence (6): delaunayTriangulation
    (P,T) connectivity constructor and property access
    (dt.Points / dt.ConnectivityList) do not exist; the local
    [T,info] form is exact.  [V,R] = voronoiDiagram(dt) likewise;
    the local clipped-cells form is exact.
D15. 43 documented geometry names undefined (43/43 probes).
    FIXED HERE (23): boundary (alpha-spectrum shrink factor,
    s=0 is the convex hull; polyshape boundary dispatch),
    boundingbox, isinterior, numregions, numboundaries, numsides,
    holes, ishole, rmholes, regions, addboundary, rmboundary,
    rotate, scale, translate, nearestvertex, issimplified,
    nsidedpoly, incenter and freeBoundary (local (P,T) convention,
    as circumcenter), delaunayn, tsearchn, dsearchn.  The other
    20 stay catalogued: triangulation, alphaShape, subtract,
    simplify, overlaps, turningdist, boundaryshape,
    sortboundaries, sortregions, rmslivers, polybuffer,
    edgeAttachments, vertexAttachments, convexHull,
    voronoiVertices, nearestNeighbor, tsearch, dsearch,
    createns, rangesearch (object classes, general boolean
    difference/buffer, or search-tree objects).
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]

    def err(msg):
        raise EvalError(msg)

    def mat(name, v, allow_nan=False):
        if H["text_of"](v) is not None:
            err(f"{name}: ورودی باید ماتریس عددی باشد، نه رشته")
        try:
            a = H["as_array"](v)
        except EvalError:
            err(f"{name}: ورودی باید ماتریس عددی باشد")
        if not isinstance(a, np.ndarray) or a.ndim != 2 or a.size == 0:
            err(f"{name}: ورودی باید ماتریس عددی ناتهی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(f"{name}: مختصات باید حقیقی باشند")
            a = a.real
        a = np.asarray(a, dtype=float)
        if np.any(np.isinf(a)) or (not allow_nan and np.any(np.isnan(a))):
            err(f"{name}: مختصات نامتناهی"
                + ("" if allow_nan else " یا NaN") + " پذیرفته نیست")
        return a

    def scalar_of(name, v):
        a = mat(name, v)
        if a.size != 1:
            err(f"{name}: عدد اسکالر می‌خواهد")
        return float(a.ravel()[0])

    # ---------------------------------------------- polyshape struct
    def is_shape(v):
        return isinstance(v, StructArray) and "Vertices" in v.fields

    def loops_of(name, v):
        if not is_shape(v):
            err(f"{name}: ورودی باید polyshape باشد")
        V = np.asarray(v.data[0][0]["Vertices"], dtype=float)
        loops, cur = [], []
        for row in list(V) + [[np.nan, np.nan]]:
            if np.isnan(row).any():
                if cur:
                    loops.append(np.array(cur))
                    cur = []
            else:
                cur.append(row)
        return loops

    def signed_area(P):
        return 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1)
                                  - np.roll(P[:, 0], -1) * P[:, 1]))

    def make_shape(loops):
        rows, area, per, cx, cy, nreg = [], 0.0, 0.0, 0.0, 0.0, 0
        for P in loops:
            a = signed_area(P)
            area += a
            if a > 0:
                nreg += 1
            x, y = P[:, 0], P[:, 1]
            xn, yn = np.roll(x, -1), np.roll(y, -1)
            per += float(np.sum(np.hypot(xn - x, yn - y)))
            cr = x * yn - xn * y
            cx += float(np.sum((x + xn) * cr))
            cy += float(np.sum((y + yn) * cr))
            if rows:
                rows.append([np.nan, np.nan])
            rows.extend([list(p) for p in P])
        cent = (np.array([[cx / (6 * area), cy / (6 * area)]])
                if abs(area) > 1e-300 else np.array([[np.nan, np.nan]]))
        verts = np.array(rows, dtype=float) if rows else np.empty((0, 2))
        return StructArray(
            ["Vertices", "Area", "Perimeter", "NumRegions", "Centroid"],
            [[{"Vertices": verts,
               "Area": np.array([[abs(area)]]),
               "Perimeter": np.array([[per]]),
               "NumRegions": np.array([[float(nreg)]]),
               "Centroid": cent}]])

    def shape_array(shapes):
        """Column array of polyshape structs (holes/regions)."""
        if not shapes:
            return make_shape([])
        fields = shapes[0].fields
        return StructArray(fields, [[s.data[0][0]] for s in shapes])

    def point_in_loops(q, loops):
        inside, on = False, False
        for P in loops:
            for i in range(len(P)):
                a, b = P[i], P[(i + 1) % len(P)]
                ab = b - a
                den = float(ab @ ab)
                t = 0.0 if den == 0 else max(
                    0.0, min(1.0, float((q - a) @ ab) / den))
                if np.linalg.norm(q - (a + t * ab)) <= 1e-9 * max(
                        1.0, float(np.max(np.abs(P)))):
                    on = True
                if (a[1] > q[1]) != (b[1] > q[1]):
                    xin = a[0] + (q[1] - a[1]) * (b[0] - a[0]) / (
                        b[1] - a[1])
                    if xin > q[0]:
                        inside = not inside
        return inside or on, on

    # --------------------------------------------------- query names
    def boundingbox(it, a):
        if len(a) != 1:
            err("boundingbox یک ورودی می‌خواهد: lim = boundingbox(P)")
        loops = loops_of("boundingbox", a[0])
        if not loops:
            return multi_out(it, [np.full((2, 2), np.nan)])
        V = np.vstack(loops)
        lim = np.array([[V[:, 0].min(), V[:, 1].min()],
                        [V[:, 0].max(), V[:, 1].max()]])
        if it._nout_stack and it._nout_stack[-1] == 2:
            return multi_out(it, [lim[:, [0]].T, lim[:, [1]].T])
        return lim

    def isinterior(it, a):
        if len(a) == 3:
            x = mat("isinterior", a[1], allow_nan=True).ravel()
            y = mat("isinterior", a[2], allow_nan=True).ravel()
            if len(x) != len(y):
                err("isinterior: طول x و y برابر نیست")
            Q = np.column_stack([x, y])
        elif len(a) == 2:
            Q = mat("isinterior", a[1], allow_nan=True)
            if Q.shape[1] != 2:
                err("isinterior: P باید دو ستون داشته باشد")
        else:
            err("isinterior دو یا سه ورودی می‌خواهد: "
                "[in, on] = isinterior(P, x, y)")
        loops = loops_of("isinterior", a[0])
        inside = np.zeros(len(Q), dtype=bool)
        on = np.zeros(len(Q), dtype=bool)
        for i, q in enumerate(Q):
            if np.all(np.isfinite(q)):
                inside[i], on[i] = point_in_loops(q, loops)
        return multi_out(it, [inside.reshape(-1, 1), on.reshape(-1, 1)])

    def numregions(it, a):
        if len(a) != 1:
            err("numregions یک ورودی می‌خواهد")
        loops = loops_of("numregions", a[0])
        return np.array([[float(sum(1 for P in loops
                                     if signed_area(P) > 0))]])

    def numboundaries(it, a):
        if len(a) != 1:
            err("numboundaries یک ورودی می‌خواهد")
        return np.array([[float(len(loops_of("numboundaries", a[0])))]])

    def numsides(it, a):
        if len(a) != 1:
            err("numsides یک ورودی می‌خواهد")
        loops = loops_of("numsides", a[0])
        return np.array([[float(sum(len(P) for P in loops))]])

    def ishole(it, a):
        if len(a) not in (1, 2):
            err("ishole یک یا دو ورودی می‌خواهد")
        loops = loops_of("ishole", a[0])
        flags = np.array([[signed_area(P) < 0] for P in loops],
                         dtype=bool)
        if len(a) == 2:
            idx = mat("ishole", a[1]).ravel().astype(int)
            if np.any(idx < 1) or np.any(idx > len(loops)):
                err("ishole: اندیس مرز بیرون از بازه است")
            return flags[idx - 1].reshape(-1, 1)
        return flags

    def holes(it, a):
        if len(a) != 1:
            err("holes یک ورودی می‌خواهد")
        loops = loops_of("holes", a[0])
        return shape_array([make_shape([P[::-1]])
                            for P in loops if signed_area(P) < 0])

    def rmholes(it, a):
        if len(a) != 1:
            err("rmholes یک ورودی می‌خواهد")
        loops = loops_of("rmholes", a[0])
        return make_shape([P for P in loops if signed_area(P) > 0])

    def regions(it, a):
        if len(a) != 1:
            err("regions یک ورودی می‌خواهد")
        loops = loops_of("regions", a[0])
        outers = [P for P in loops if signed_area(P) > 0]
        hole_loops = [P for P in loops if signed_area(P) < 0]
        shapes = []
        for outer in outers:
            mine = [outer] + [h for h in hole_loops
                              if point_in_loops(h[0], [outer])[0]]
            shapes.append(make_shape(mine))
        return shape_array(shapes)

    def nearestvertex(it, a):
        if len(a) != 3:
            err("nearestvertex سه ورودی می‌خواهد: "
                "[idx, dist] = nearestvertex(P, x, y)")
        if not is_shape(a[0]):
            err("nearestvertex: ورودی باید polyshape باشد")
        V = np.asarray(a[0].data[0][0]["Vertices"], dtype=float)
        x = mat("nearestvertex", a[1]).ravel()
        y = mat("nearestvertex", a[2]).ravel()
        if len(x) != len(y):
            err("nearestvertex: طول x و y برابر نیست")
        valid = ~np.isnan(V).any(axis=1)
        idx_out, dist_out = [], []
        for q in np.column_stack([x, y]):
            d = np.linalg.norm(V - q, axis=1)
            d[~valid] = np.inf
            j = int(np.argmin(d))
            idx_out.append(j + 1.0)
            dist_out.append(d[j])
        return multi_out(it, [np.array(idx_out).reshape(-1, 1),
                              np.array(dist_out).reshape(-1, 1)])

    def issimplified(it, a):
        if len(a) != 1:
            err("issimplified یک ورودی می‌خواهد")
        loops = loops_of("issimplified", a[0])
        segs = []
        for li, P in enumerate(loops):
            for i in range(len(P)):
                segs.append((li, i, P[i], P[(i + 1) % len(P)]))
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                li, ii, p, p2 = segs[i]
                lj, jj, q, q2 = segs[j]
                if li == lj and (abs(ii - jj) <= 1 or
                                 {ii, jj} == {0, len(loops[li]) - 1}):
                    continue
                r, s = p2 - p, q2 - q
                den = r[0] * s[1] - r[1] * s[0]
                if abs(den) < 1e-300:
                    continue
                t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
                u = ((q[0] - p[0]) * r[1] - (q[1] - p[1]) * r[0]) / den
                if 0 < t < 1 and 0 < u < 1:
                    return np.array([[False]])
        return np.array([[True]])

    # ------------------------------------------------ transform names
    def transform(name, a, fn, center_default="centroid"):
        loops = loops_of(name, a[0])
        if not loops:
            return make_shape([])
        return make_shape([fn(P) for P in loops])

    def center_of(name, a, idx, loops):
        if len(a) > idx:
            c = mat(name, a[idx]).ravel()
            if c.size != 2:
                err(f"{name}: مرکز باید [x y] باشد")
            return c
        shape = make_shape(loops)
        return np.asarray(shape.data[0][0]["Centroid"],
                          dtype=float).ravel()

    def rotate(it, a):
        if len(a) not in (2, 3):
            err("rotate دو یا سه ورودی می‌خواهد: "
                "Q = rotate(P, angle, center)")
        loops = loops_of("rotate", a[0])
        ang = math.radians(scalar_of("rotate", a[1]))
        c = center_of("rotate", a, 2, loops)
        R = np.array([[math.cos(ang), -math.sin(ang)],
                      [math.sin(ang), math.cos(ang)]])
        return transform("rotate", a, lambda P: (P - c) @ R.T + c)

    def scale(it, a):
        if len(a) not in (2, 3):
            err("scale دو یا سه ورودی می‌خواهد: "
                "Q = scale(P, factor, center)")
        loops = loops_of("scale", a[0])
        f = mat("scale", a[1]).ravel()
        if f.size == 1:
            f = np.array([f[0], f[0]])
        elif f.size != 2:
            err("scale: ضریب اسکالر یا [sx sy] است")
        c = center_of("scale", a, 2, loops)
        return transform("scale", a, lambda P: (P - c) * f + c)

    def translate(it, a):
        if len(a) == 2:
            d = mat("translate", a[1]).ravel()
            if d.size != 2:
                err("translate: جابه‌جایی باید [dx dy] باشد")
        elif len(a) == 3:
            d = np.array([scalar_of("translate", a[1]),
                          scalar_of("translate", a[2])])
        else:
            err("translate دو یا سه ورودی می‌خواهد: "
                "Q = translate(P, [dx dy])")
        return transform("translate", a, lambda P: P + d)

    def addboundary(it, a):
        if len(a) != 3:
            err("addboundary سه ورودی می‌خواهد: "
                "Q = addboundary(P, x, y)")
        loops = loops_of("addboundary", a[0])
        x = mat("addboundary", a[1]).ravel()
        y = mat("addboundary", a[2]).ravel()
        if len(x) != len(y) or len(x) < 3:
            err("addboundary: مرز دست‌کم سه رأس می‌خواهد")
        P = np.column_stack([x, y])
        if np.allclose(P[0], P[-1]):
            P = P[:-1]
        # Inside an existing solid -> hole (CW); otherwise solid (CCW)
        inside, _ = point_in_loops(P[0], loops) if loops else (False, 0)
        if inside and signed_area(P) > 0:
            P = P[::-1]
        elif not inside and signed_area(P) < 0:
            P = P[::-1]
        return make_shape(loops + [P])

    def rmboundary(it, a):
        if len(a) != 2:
            err("rmboundary دو ورودی می‌خواهد: Q = rmboundary(P, id)")
        loops = loops_of("rmboundary", a[0])
        idx = mat("rmboundary", a[1]).ravel().astype(int)
        if np.any(idx < 1) or np.any(idx > len(loops)):
            err("rmboundary: اندیس مرز بیرون از بازه است")
        keep = [P for i, P in enumerate(loops, 1) if i not in set(idx)]
        return make_shape(keep)

    def nsidedpoly(it, a):
        if not a:
            err("nsidedpoly دست‌کم یک ورودی می‌خواهد: "
                "P = nsidedpoly(n, 'Center', [x y], 'Radius', r)")
        n = int(round(scalar_of("nsidedpoly", a[0])))
        if n < 3:
            err("nsidedpoly: n دست‌کم 3 است")
        center, radius, side = np.zeros(2), None, None
        rest = list(a[1:])
        while rest:
            key = H["text_of"](rest[0])
            if key is None or len(rest) < 2:
                err("nsidedpoly: گزینه‌ها نام-مقدارند")
            key = key.lower()
            if key == "center":
                center = mat("nsidedpoly", rest[1]).ravel()
                if center.size != 2:
                    err("nsidedpoly: Center باید [x y] باشد")
            elif key == "radius":
                radius = scalar_of("nsidedpoly", rest[1])
            elif key == "sidelength":
                side = scalar_of("nsidedpoly", rest[1])
            else:
                err(f"nsidedpoly: گزینهٔ '{key}' شناخته نیست")
            rest = rest[2:]
        if radius is not None and side is not None:
            err("nsidedpoly: Radius و SideLength با هم نمی‌آیند")
        if side is not None:
            radius = side / (2 * math.sin(math.pi / n))
        if radius is None:
            radius = 1.0
        if radius <= 0:
            err("nsidedpoly: شعاع مثبت است")
        ang = math.pi / 2 + 2 * math.pi * np.arange(n) / n
        P = center + radius * np.column_stack([np.cos(ang), np.sin(ang)])
        return make_shape([P])

    # ------------------------------------------------- boundary (alpha)
    def circumradius(P, T):
        # circumradius of each simplex via Cayley-Menger / edge formula
        out = []
        for row in T:
            Q = P[row]
            if len(row) == 3:
                a, b, c = (np.linalg.norm(Q[1] - Q[2]),
                           np.linalg.norm(Q[0] - Q[2]),
                           np.linalg.norm(Q[0] - Q[1]))
                area2 = abs(np.cross(Q[1] - Q[0], Q[2] - Q[0]))
                out.append(a * b * c / (2 * area2) if area2 else np.inf)
            else:  # tetrahedron: solve for circumcentre
                A = 2 * (Q[1:] - Q[0])
                rhs = np.sum(Q[1:] ** 2, axis=1) - np.sum(Q[0] ** 2)
                try:
                    ctr = np.linalg.solve(A, rhs)
                    out.append(np.linalg.norm(ctr - Q[0]))
                except np.linalg.LinAlgError:
                    out.append(np.inf)
        return np.array(out)

    def boundary(it, a):
        if a and is_shape(a[0]):
            # polyshape boundary coordinates, NaN-separated
            loops = loops_of("boundary", a[0])
            rows = []
            for P in loops:
                if rows:
                    rows.append([np.nan, np.nan])
                rows.extend([list(p) for p in P])
            V = np.array(rows, dtype=float) if rows else np.empty((0, 2))
            return multi_out(it, [V[:, [0]], V[:, [1]]])
        # point-set boundary: (x,y[,s]) | (x,y,z[,s]) | (P[,s])
        s = 0.5
        args = list(a)
        if args and not isinstance(args[-1], (str, CellArray)) \
                and np.asarray(H["as_array"](args[-1])).size == 1 \
                and len(args) >= 2:
            s = scalar_of("boundary", args.pop())
        if len(args) == 1:
            P = mat("boundary", args[0])
        elif len(args) in (2, 3):
            cols = [mat("boundary", v).ravel() for v in args]
            if len({len(c) for c in cols}) != 1:
                err("boundary: طول مختصات برابر نیست")
            P = np.column_stack(cols)
        else:
            err("boundary: k = boundary(x, y, s) یا boundary(P, s)")
        if P.shape[1] not in (2, 3):
            err("boundary: نقاط دو یا سه ستون می‌خواهند")
        if not 0.0 <= s <= 1.0:
            err("boundary: ضریب انقباض s میان 0 و 1 است")
        d = P.shape[1]
        if len(P) < d + 1:
            err(f"boundary: دست‌کم {d + 1} نقطه لازم است")
        from scipy.spatial import ConvexHull, Delaunay, QhullError
        try:
            if s == 0.0:
                hull = ConvexHull(P)
                if d == 2:
                    k = hull.vertices.astype(float) + 1
                    k = np.concatenate([k, k[:1]]).reshape(-1, 1)
                    return multi_out(it, [k, np.array([[hull.volume]])])
                return multi_out(it, [hull.simplices.astype(float) + 1,
                                      np.array([[hull.volume]])])
            tri = Delaunay(P)
        except QhullError:
            err("boundary: نقاط هم‌خط/هم‌صفحه‌اند یا تبهگن است")
        T = tri.simplices
        radii = circumradius(P, T)
        spectrum = np.unique(radii[np.isfinite(radii)])[::-1]
        if len(spectrum) == 0:
            err("boundary: پیکربندی تبهگن است")
        # Alpha at fraction s through the descending alpha
        # spectrum (s=0: largest, the hull; s=1: smallest);
        # s=1 is the tightest single-region shape, so walk alpha
        # up until the kept simplices form one connected region
        # using every point.
        start = int(round(s * (len(spectrum) - 1)))
        for cand in range(start, -1, -1):
            alpha = spectrum[cand]
            kept = T[radii <= alpha * (1 + 1e-12)]
            used = set(int(v) for row in kept for v in row)
            if len(used) < len(P):
                continue
            # connectivity through shared facets
            parent = list(range(len(kept)))

            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i
            facet_owner = {}
            for i, row in enumerate(kept):
                for j in range(len(row)):
                    facet = tuple(sorted(int(v) for k2, v in
                                         enumerate(row) if k2 != j))
                    if facet in facet_owner:
                        ri, rj = find(i), find(facet_owner[facet])
                        if ri != rj:
                            parent[ri] = rj
                    else:
                        facet_owner[facet] = i
            if len({find(i) for i in range(len(kept))}) == 1:
                break
        else:
            kept = T
        # boundary facets: facets owned by exactly one kept simplex
        from collections import Counter
        facets = Counter()
        for row in kept:
            for j in range(len(row)):
                facets[tuple(sorted(int(v) for k2, v in enumerate(row)
                                    if k2 != j))] += 1
        bfacets = [f for f, c in facets.items() if c == 1]
        if d == 3:
            vol = 0.0
            for row in kept:
                Q = P[row]
                vol += abs(np.linalg.det(Q[1:] - Q[0])) / 6.0
            K = np.array(bfacets, dtype=float) + 1
            return multi_out(it, [K, np.array([[vol]])])
        # 2-D: directed boundary edges of CCW kept triangles,
        # stitched into loops; take the outer (largest) loop
        directed = set()
        for row in kept:
            tri_pts = P[row]
            if signed_area(tri_pts) < 0:
                row = row[::-1]
            for j in range(3):
                directed.add((int(row[j]), int(row[(j + 1) % 3])))
        bedges = [(u, v) for (u, v) in directed if (v, u) not in directed]
        nxt = {}
        for u, v in bedges:
            nxt.setdefault(u, []).append(v)
        loops, seen = [], set()
        for u, v in bedges:
            if (u, v) in seen:
                continue
            loop, prev, cur = [u], u, v
            seen.add((u, v))
            while cur != u and len(loop) <= len(bedges) + 2:
                loop.append(cur)
                cands = nxt.get(cur, [])
                if not cands:
                    break
                if len(cands) == 1:
                    w = cands[0]
                else:
                    # pinch vertex: keep the face on the left,
                    # sharpest right turn from the incoming edge
                    base = math.atan2(P[cur][1] - P[prev][1],
                                      P[cur][0] - P[prev][0])
                    w = min(cands, key=lambda w: (
                        base - math.atan2(P[w][1] - P[cur][1],
                                          P[w][0] - P[cur][0]))
                        % (2 * math.pi))
                seen.add((cur, w))
                prev, cur = cur, w
            if cur == u and len(loop) >= 3:
                loops.append(loop)
        if not loops:
            err("boundary: مرزی ساخته نشد")
        outer = max(loops, key=lambda lp: abs(signed_area(P[lp])))
        k = np.array(outer + outer[:1], dtype=float).reshape(-1, 1) + 1
        return multi_out(it, [k, np.array([[abs(signed_area(
            P[outer]))]])])

    # ------------------------------------------- triangulation helpers
    def points_tri(name, a):
        P = mat(name, a[0])
        T = mat(name, a[1])
        if T.shape[1] != P.shape[1] + 1:
            err(f"{name}: T باید {P.shape[1] + 1} ستون داشته باشد")
        if np.any(T != np.round(T)) or T.min() < 1 or T.max() > len(P):
            err(f"{name}: اندیس‌های T صحیح و میان 1 و {len(P)} باشند")
        return P, T.astype(int) - 1

    def incenter(it, a):
        if len(a) != 2:
            err("incenter دو ورودی می‌خواهد: [C, R] = incenter(P, T)")
        P, T = points_tri("incenter", a)
        if P.shape[1] != 2:
            err("incenter: نقاط دوبعدی می‌خواهند")
        C = np.empty((len(T), 2))
        R = np.empty((len(T), 1))
        for i, row in enumerate(T):
            Q = P[row]
            sides = np.array([np.linalg.norm(Q[1] - Q[2]),
                              np.linalg.norm(Q[0] - Q[2]),
                              np.linalg.norm(Q[0] - Q[1])])
            per = sides.sum()
            C[i] = (sides @ Q) / per
            area = abs(signed_area(Q))
            R[i, 0] = 2 * area / per if per else 0.0
        return multi_out(it, [C, R])

    def free_boundary(it, a):
        if len(a) != 2:
            err("freeBoundary دو ورودی می‌خواهد: "
                "F = freeBoundary(P, T)")
        P, T = points_tri("freeBoundary", a)
        from collections import Counter
        facets = Counter()
        for row in T:
            for j in range(len(row)):
                facets[tuple(sorted(int(v) for k2, v in enumerate(row)
                                    if k2 != j))] += 1
        F = np.array([f for f, c in facets.items() if c == 1],
                     dtype=float)
        if F.size == 0:
            F = np.empty((0, P.shape[1]))
        else:
            F = F + 1
        return F

    def delaunayn(it, a):
        if len(a) not in (1, 2):
            err("delaunayn یک یا دو ورودی می‌خواهد: "
                "T = delaunayn(P, options)")
        P = mat("delaunayn", a[0])
        if P.shape[1] < 2:
            err("delaunayn: نقاط دست‌کم دو ستون می‌خواهند")
        # duplicates map to their first occurrence (Qhull behaviour)
        uniq, first = np.unique(P, axis=0, return_index=True)
        order = np.argsort(first)
        uniq = uniq[order]
        if len(uniq) < P.shape[1] + 1:
            err("delaunayn: نقطهٔ یکتای کافی نیست")
        from scipy.spatial import Delaunay, QhullError
        try:
            tri = Delaunay(uniq)
        except QhullError:
            err("delaunayn: نقاط در زیرفضای کم‌بعدترند یا تبهگن است")
        return first[order][tri.simplices].astype(float) + 1

    def tsearchn(it, a):
        if len(a) == 2:
            P = mat("tsearchn", a[0])
            Q = mat("tsearchn", a[1])
            T = delaunayn(it, [P]).astype(int) - 1
        elif len(a) == 3:
            P, T = points_tri("tsearchn", a)
            Q = mat("tsearchn", a[2])
        else:
            err("tsearchn دو یا سه ورودی می‌خواهد: "
                "[k, bary] = tsearchn(X, T, XI)")
        if Q.shape[1] != P.shape[1]:
            err("tsearchn: XI باید همان شمار ستون X را داشته باشد")
        d = P.shape[1]
        k = np.full((len(Q), 1), np.nan)
        bary = np.full((len(Q), d + 1), np.nan)
        for qi, q in enumerate(Q):
            for ti, row in enumerate(T):
                M = np.vstack([P[row].T, np.ones(d + 1)])
                try:
                    lam = np.linalg.solve(M, np.append(q, 1.0))
                except np.linalg.LinAlgError:
                    continue
                if lam.min() >= -1e-12:
                    k[qi, 0] = ti + 1
                    bary[qi] = np.clip(lam, 0, None)
                    bary[qi] /= bary[qi].sum()
                    break
        return multi_out(it, [k, bary])

    def dsearchn(it, a):
        if len(a) == 2:
            P = mat("dsearchn", a[0])
            Q = mat("dsearchn", a[1])
        elif len(a) == 3:
            P, _T = points_tri("dsearchn", a)
            Q = mat("dsearchn", a[2])
        else:
            err("dsearchn دو یا سه ورودی می‌خواهد: "
                "[k, d] = dsearchn(X, T, XI)")
        if Q.shape[1] != P.shape[1]:
            err("dsearchn: XI باید همان شمار ستون X را داشته باشد")
        from scipy.spatial import cKDTree
        dist, idx = cKDTree(P).query(Q)
        return multi_out(it, [(idx + 1).astype(float).reshape(-1, 1),
                              np.asarray(dist).reshape(-1, 1)])

    cat = "هندسهٔ محاسباتی"
    return {
        "boundary": (boundary,
                     "k = boundary(x, y, s)  |  [k, v] = boundary(P, s)\n"
                     "مرز هم‌شکل پیرامون نقاط با ضریب انقباض s میان 0 و 1: "
                     "s=0 پوستهٔ محدب و s=1 تنگ‌ترین مرز تک‌ناحیه‌ای است "
                     "(طیف آلفای مثلث‌بندی دلونی). در دوبعدی k حلقهٔ بستهٔ "
                     "اندیس‌ها و v مساحت دربرگرفته است؛ در سه‌بعدی k وجه‌های "
                     "مرزی و v حجم است. روی polyshape مختصات مرز را با "
                     "جداکنندهٔ NaN می‌دهد.\n"
                     "مثال: [k, v] = boundary([0 1 1 0 0.5], [0 0 1 1 0.5], 0)",
                     (-1, 2), cat),
        "boundingbox": (boundingbox,
                        "lim = boundingbox(P)  |  [xlim, ylim] = boundingbox(P)\n"
                        "جعبهٔ محصور polyshape: lim سطر نخست [xmin ymin] و "
                        "سطر دوم [xmax ymax] است.\n"
                        "مثال: lim = boundingbox(polyshape([0 2 2 0], [0 0 1 1]))",
                        (1, 2), cat),
        "isinterior": (isinterior,
                       "[in, on] = isinterior(P, x, y)  |  isinterior(P, Q)\n"
                       "نقطه‌های پرسش درون polyshape (یا روی مرز) هستند یا نه؛ "
                       "on روی مرز بودن را جدا می‌گوید. نقطهٔ NaN بیرون است.\n"
                       "مثال: in = isinterior(polyshape([0 1 1 0], [0 0 1 1]), 0.5, 0.5)",
                       (-1, 2), cat),
        "numregions": (numregions,
                       "n = numregions(P)\n"
                       "شمار ناحیه‌های جامد polyshape (همان NumRegions).\n"
                       "مثال: n = numregions(polyshape([0 1 1 0], [0 0 1 1]))",
                       (1, 1), cat),
        "numboundaries": (numboundaries,
                          "n = numboundaries(P)\n"
                          "شمار همهٔ مرزهای polyshape، بیرونی و سوراخ‌ها.\n"
                          "مثال: n = numboundaries(polyshape([0 1 1 0], [0 0 1 1]))",
                          (1, 1), cat),
        "numsides": (numsides,
                     "n = numsides(P)\n"
                     "شمار کل ضلع‌های (رأس‌های) همهٔ مرزهای polyshape.\n"
                     "مثال: n = numsides(polyshape([0 1 1 0], [0 0 1 1]))",
                     (1, 1), cat),
        "holes": (holes,
                  "H = holes(P)\n"
                  "مرزهای سوراخ polyshape به صورت آرایه‌ای از polyshapeهای "
                  "جامد.\n"
                  "مثال: H = holes(polyintersect(polyshape([0 4 4 0], [0 0 4 4]), polyshape([1 2 2 1], [1 1 2 2])))",
                  (1, 1), cat),
        "ishole": (ishole,
                   "tf = ishole(P)  |  tf = ishole(P, boundaryID)\n"
                   "برای هر مرز polyshape می‌گوید سوراخ است یا نه.\n"
                   "مثال: tf = ishole(polyshape([0 1 1 0], [0 0 1 1]))",
                   (-1, 1), cat),
        "rmholes": (rmholes,
                    "Q = rmholes(P)\n"
                    "polyshape بی‌سوراخ: مرزهای سوراخ برداشته می‌شوند.\n"
                    "مثال: Q = rmholes(polyshape([0 1 1 0], [0 0 1 1]))",
                    (1, 1), cat),
        "regions": (regions,
                    "R = regions(P)\n"
                    "هر ناحیهٔ جامد polyshape (با سوراخ‌های خودش) یک عنصر "
                    "از آرایهٔ خروجی است.\n"
                    "مثال: R = regions(polyshape([0 1 1 0], [0 0 1 1]))",
                    (1, 1), cat),
        "addboundary": (addboundary,
                        "Q = addboundary(P, x, y)\n"
                        "مرز تازه به polyshape می‌افزاید: درون ناحیهٔ جامد "
                        "سوراخ و بیرون آن ناحیهٔ جامد تازه می‌شود.\n"
                        "مثال: Q = addboundary(polyshape([0 4 4 0], [0 0 4 4]), [1 2 2 1], [1 1 2 2])",
                        (3, 1), cat),
        "rmboundary": (rmboundary,
                       "Q = rmboundary(P, boundaryID)\n"
                       "مرز شمارهٔ boundaryID را از polyshape برمی‌دارد.\n"
                       "مثال: Q = rmboundary(polyshape([0 1 1 0], [0 0 1 1]), 1)",
                       (2, 1), cat),
        "rotate": (rotate,
                   "Q = rotate(P, angle)  |  rotate(P, angle, center)\n"
                   "polyshape را angle درجه پادساعتگرد حول مرکز (پیش‌فرض: "
                   "مرکز هندسی) می‌چرخاند؛ مساحت و محیط ثابت می‌مانند.\n"
                   "مثال: Q = rotate(polyshape([0 2 2 0], [0 0 1 1]), 90)",
                   (-1, 1), cat),
        "scale": (scale,
                  "Q = scale(P, factor)  |  scale(P, [sx sy], center)\n"
                  "polyshape را با ضریب factor حول مرکز (پیش‌فرض: مرکز "
                  "هندسی) بزرگ و کوچک می‌کند؛ مساحت در factor^2 ضرب می‌شود.\n"
                  "مثال: Q = scale(polyshape([0 1 1 0], [0 0 1 1]), 2)",
                  (-1, 1), cat),
        "translate": (translate,
                      "Q = translate(P, [dx dy])  |  translate(P, dx, dy)\n"
                      "polyshape را به اندازهٔ [dx dy] جابه‌جا می‌کند.\n"
                      "مثال: Q = translate(polyshape([0 1 1 0], [0 0 1 1]), [3 4])",
                      (-1, 1), cat),
        "nearestvertex": (nearestvertex,
                          "[idx, dist] = nearestvertex(P, x, y)\n"
                          "نزدیک‌ترین رأس polyshape به هر نقطهٔ پرسش: idx "
                          "سطر رأس در Vertices و dist فاصله است.\n"
                          "مثال: [idx, dist] = nearestvertex(polyshape([0 1 1 0], [0 0 1 1]), 2, 0)",
                          (3, 2), cat),
        "issimplified": (issimplified,
                         "tf = issimplified(P)\n"
                         "polyshape ساده و بی‌خودتقاطع است یا نه.\n"
                         "مثال: tf = issimplified(polyshape([0 1 1 0], [0 0 1 1]))",
                         (1, 1), cat),
        "nsidedpoly": (nsidedpoly,
                       "P = nsidedpoly(n, 'Center', [x y], 'Radius', r)\n"
                       "چندضلعی منتظم nضلعی به صورت polyshape؛ پیش‌فرض مرکز "
                       "مبدأ و شعاع 1 است و 'SideLength' طول ضلع را می‌دهد.\n"
                       "مثال: P = nsidedpoly(6, 'Radius', 2); a = area(P)",
                       (-1, 1), cat),
        "incenter": (incenter,
                     "[C, R] = incenter(P, T)\n"
                     "مرکز و شعاع دایرهٔ محاطی هر مثلث T از نقاط P؛ هر سطر "
                     "C مرکز و R شعاع متناظر است.\n"
                     "مثال: [C, R] = incenter([0 0; 3 0; 0 4], [1 2 3])",
                     (2, 2), cat),
        "freeBoundary": (free_boundary,
                         "F = freeBoundary(P, T)\n"
                         "یال‌های مرزی مثلث‌بندی (P,T): یال‌هایی که تنها در یک "
                         "مثلث‌اند، هر سطر دو اندیس 1-مبنا.\n"
                         "مثال: F = freeBoundary([0 0; 1 0; 0 1; 1 1], delaunay([0 0; 1 0; 0 1; 1 1]))",
                         (2, 1), cat),
        "delaunayn": (delaunayn,
                      "T = delaunayn(P)  |  delaunayn(P, options)\n"
                      "مثلث‌بندی دلونی Nبعدی نقاط P: هر سطر T اندیس‌های "
                      "1-مبنای رأس‌های یک سیمپلکس است. نقطهٔ تکراری به "
                      "نخستین نمونه‌اش نگاشته می‌شود.\n"
                      "مثال: T = delaunayn([0 0 0; 1 0 0; 0 1 0; 0 0 1; 1 1 1])",
                      (-1, 1), cat),
        "tsearchn": (tsearchn,
                     "[k, bary] = tsearchn(X, T, XI)  |  tsearchn(X, XI)\n"
                     "برای هر نقطهٔ XI سیمپلکس دربرگیرنده از مثلث‌بندی "
                     "(X,T) و مختصات باری‌سنتریک آن؛ بیرون از پوسته k=NaN "
                     "و سطر bary همه NaN است.\n"
                     "مثال: k = tsearchn([0 0; 1 0; 0 1], [1 2 3], [0.1 0.1])",
                     (-1, 2), cat),
        "dsearchn": (dsearchn,
                     "[k, d] = dsearchn(X, T, XI)  |  dsearchn(X, XI)\n"
                     "نزدیک‌ترین نقطهٔ X به هر نقطهٔ XI: k اندیس 1-مبنا و "
                     "d فاصله است.\n"
                     "مثال: [k, d] = dsearchn([0 0; 3 4], [0 0])",
                     (-1, 2), cat),
    }
