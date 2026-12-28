#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 266 Lane-2 scratch: computational-geometry differential fuzz.

Seeds 266266/2718/42.  References: scipy.spatial (Delaunay, Voronoi,
ConvexHull, distance), closed-form shoelace/perimeter/centroid,
winding-number point-in-polygon, analytic rectangle/segment
intersection, and MathWorks contracts (shape preservation, NaN
propagation, polyshape holes, documented option forms).
Order-insensitive comparisons where MATLAB ordering is unspecified
(simplex/facet/segment order, vertex order inside a simplex).
Prints per-section cases/mismatches and first repro per class.
"""
import collections
import math

import numpy as np
from scipy import spatial
from scipy.spatial import distance as sdist

import mr

SEEDS = [266266, 2718, 42]
counts = collections.Counter()
bad = collections.Counter()
repro = {}


def check(section, cls, ok, detail=""):
    counts[section] += 1
    if not ok:
        bad[cls] += 1
        repro.setdefault(cls, detail)


class It:
    def __init__(self, nout=1):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(266)

    def call_named(self, name, args, nout=1):
        return mr.BUILTINS[name](It(nout), list(args))


def call(name, args, nout=1):
    if name not in mr.BUILTINS:
        raise KeyError(name)
    return mr.BUILTINS[name](It(nout), list(args))


def arr(v):
    return np.asarray(v, dtype=float)


def close(a, b, tol=1e-9):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and np.allclose(
        a, b, rtol=tol, atol=tol, equal_nan=True)


def trycall(name, args, nout=1):
    """(ok, value-or-exception)."""
    try:
        return True, call(name, args, nout)
    except Exception as e:  # noqa: BLE001 - fuzz records all
        return False, e


def simplex_set(T):
    return {tuple(sorted(int(v) for v in row)) for row in arr(T)}


# ------------------------------------------------------------- inventory
INVENTORY = (
    "delaunay delaunayTriangulation triangulation voronoi "
    "voronoiDiagram convhull convhulln polyshape area perimeter "
    "centroid pdist squareform pdist2 inpolygon polyarea rectint "
    "polyxpoly voronoin circumcenter pointLocation inconvexhull "
    "polyintersect polyunion polycontains polyperimeter "
    "polycentroid triangulatePolygon minboundcircle "
    "alphaShape boundary boundingbox isinterior subtract simplify "
    "regions numregions numboundaries numsides holes ishole "
    "rmholes addboundary rmboundary rotate scale translate "
    "polybuffer nearestvertex incenter edgeAttachments "
    "vertexAttachments freeBoundary convexHull voronoiVertices "
    "nearestNeighbor delaunayn tsearchn dsearchn tsearch dsearch "
    "nsidedpoly issimplified overlaps turningdist boundaryshape "
    "sortboundaries sortregions rmslivers createns rangesearch"
).split()

# names this step adds in ext_fuzz266 (exact contract available)
FIXED_NAMES = set(
    "boundary boundingbox isinterior numregions numboundaries "
    "numsides holes ishole rmholes rotate scale translate "
    "nearestvertex incenter freeBoundary delaunayn tsearchn "
    "dsearchn nsidedpoly issimplified regions addboundary "
    "rmboundary".split())


def inventory():
    for n in INVENTORY:
        present = n in mr.BUILTINS
        cls = "missing-fixed" if n in FIXED_NAMES else "missing-catalogued"
        check("inventory", cls, present, f"{n} undefined")


# ------------------------------------------------------------- delaunay
def fuzz_delaunay(rng, seed):
    for it in range(120):
        n = int(rng.integers(3, 40))
        P = rng.normal(size=(n, 2)) * rng.choice([1, 10, 0.01])
        if it % 5 == 4:  # integer grid (cocircular degeneracies)
            g = np.array([(i, j) for i in range(4) for j in range(4)],
                         dtype=float)
            P = g[rng.permutation(len(g))[:n]]
        ref = spatial.Delaunay(P)
        ok, T = trycall("delaunay", [P])
        good = ok and simplex_set(T) == {
            tuple(sorted(int(v) + 1 for v in s)) for s in ref.simplices}
        check("delaunay2d", "delaunay-set", good,
              f"seed{seed} it{it} P={P.tolist()} -> {T if ok else T}")
        # (x, y) form agrees with matrix form
        ok2, T2 = trycall("delaunay", [P[:, [0]], P[:, [1]]])
        check("delaunay2d", "delaunay-xy-form",
              ok2 and simplex_set(T2) == simplex_set(T),
              f"seed{seed} it{it}")
        # total triangle area = hull area
        if ok:
            A = P[arr(T).astype(int) - 1]
            area = 0.5 * np.abs(np.cross(A[:, 1] - A[:, 0],
                                         A[:, 2] - A[:, 0])).sum()
            check("delaunay2d", "delaunay-area",
                  abs(area - spatial.ConvexHull(P).volume) < 1e-8,
                  f"seed{seed} it{it} {area}")
    for it in range(40):  # 3-D tetrahedra
        P = rng.normal(size=(int(rng.integers(4, 25)), 3))
        ref = spatial.Delaunay(P)
        ok, T = trycall("delaunay", [P])
        check("delaunay3d", "delaunay3d-set",
              ok and simplex_set(T) == {
                  tuple(sorted(int(v) + 1 for v in s))
                  for s in ref.simplices},
              f"seed{seed} it{it}")
    # edge cases, once per seed
    edge = [
        ("dup", np.array([[0., 0], [1, 0], [0, 1], [1, 1], [0, 0]]),
         "delaunay-duplicate"),
        ("collinear", np.array([[0., 0], [1, 0], [2, 0]]),
         "delaunay-collinear-error"),
        ("two", np.array([[0., 0], [1, 1]]), "delaunay-too-few"),
        ("nan", np.array([[0., 0], [1, 0], [0, np.nan], [1, 1]]),
         "delaunay-nan-error"),
        ("inf", np.array([[0., 0], [1, 0], [0, np.inf], [1, 1]]),
         "delaunay-inf-error"),
    ]
    for label, P, cls in edge:
        ok, T = trycall("delaunay", [P])
        if cls == "delaunay-duplicate":
            # MATLAB/Qhull tolerates duplicates; triangulation of the
            # unique points, duplicate index unused.
            good = ok and simplex_set(T) == simplex_set(
                call("delaunay", [P[:4]]))
        else:
            good = not ok and isinstance(T, mr.EvalError)
        check("delaunay-edge", cls, good, f"{label}: {T}")
    # options argument (Qhull options cellstr in MATLAB)
    P = rng.normal(size=(8, 2))
    ok, T = trycall("delaunay", [P[:, [0]], P[:, [1]],
                                 mr.CellArray([[np.array([[ord(c) for c in "QJ"]])]])])
    check("delaunay-edge", "delaunay-options", ok, f"options: {T}")


# -------------------------------------------------------------- voronoi
def fuzz_voronoi(rng, seed):
    for it in range(100):
        n = int(rng.integers(3, 30))
        P = rng.normal(size=(n, 2))
        ref = spatial.Voronoi(P)
        ok, out = trycall("voronoi", [P[:, [0]], P[:, [1]]], nout=2)
        segs = set()
        if ok:
            vx, vy = arr(out[0]), arr(out[1])
            for j in range(vx.shape[1]):
                a = (round(vx[0, j], 9), round(vy[0, j], 9))
                b = (round(vx[1, j], 9), round(vy[1, j], 9))
                segs.add(tuple(sorted([a, b])))
        refsegs = set()
        for i, j in ref.ridge_vertices:
            if i >= 0 and j >= 0:
                a = tuple(np.round(ref.vertices[i], 9))
                b = tuple(np.round(ref.vertices[j], 9))
                refsegs.add(tuple(sorted([a, b])))
        check("voronoi", "voronoi-segments", ok and segs == refsegs,
              f"seed{seed} it{it}")
        # voronoin: V rows (Inf first) and cells as sets
        ok, out = trycall("voronoin", [P], nout=2)
        good = ok
        if ok:
            V, C = arr(out[0]), out[1]
            good = (np.isinf(V[0]).all()
                    and {tuple(np.round(r, 9)) for r in V[1:]}
                    == {tuple(np.round(r, 9)) for r in ref.vertices})
            cells = [set(int(v) for v in arr(C.data[i][0]).ravel())
                     for i in range(n)]
            refcells = []
            for region in ref.point_region:
                refcells.append({
                    (i + 2) if i >= 0 else 1
                    for i in ref.regions[region]})
            good = good and cells == refcells
        check("voronoin", "voronoin-cells", good, f"seed{seed} it{it}")
    # collinear sites: MATLAB voronoi/voronoin still define strip cells
    P = np.array([[0., 0], [1, 0], [3, 0]])
    ok, out = trycall("voronoin", [P], nout=2)
    check("voronoi-edge", "voronoin-collinear", ok, f"collinear: {out}")
    ok, out = trycall("voronoi", [P[:, [0]], P[:, [1]]], nout=2)
    check("voronoi-edge", "voronoi-collinear", ok, f"collinear: {out}")
    P = np.array([[0., 0], [1, 0], [0, 1], [0, 0]])
    ok, out = trycall("voronoin", [P], nout=2)
    check("voronoi-edge", "voronoin-duplicate", ok, f"dup: {out}")
    P = np.array([[0., 0], [1, 0], [0, np.nan]])
    ok, out = trycall("voronoin", [P], nout=2)
    check("voronoi-edge", "voronoin-nan-error",
          not ok and isinstance(out, mr.EvalError), f"nan: {out}")


# ------------------------------------------------------------- convhull
def fuzz_convhull(rng, seed):
    for it in range(120):
        n = int(rng.integers(3, 40))
        P = rng.normal(size=(n, 2))
        if it % 6 == 5:
            P = np.round(P * 2) / 2  # grid-ish, collinear hull pts
            P = np.unique(P, axis=0)
            if len(P) < 3:
                continue
        ref = spatial.ConvexHull(P)
        ok, out = trycall("convhull", [P], nout=2)
        good = ok
        if ok:
            k = arr(out[0]).ravel().astype(int)
            good = (k[0] == k[-1] and len(k) == len(ref.vertices) + 1
                    and set(k[:-1]) == set(ref.vertices + 1)
                    and abs(arr(out[1])[0, 0] - ref.volume) < 1e-9)
            # MATLAB k is counterclockwise
            poly = P[k[:-1] - 1]
            signed = 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1)
                                  - np.roll(poly[:, 0], -1) * poly[:, 1])
            good = good and signed > 0
        check("convhull2d", "convhull2d", good, f"seed{seed} it{it}")
        # convhulln same points: facets + volume
        ok, out = trycall("convhulln", [P], nout=2)
        check("convhulln", "convhulln2d",
              ok and simplex_set(out[0]) == {
                  tuple(sorted(int(v) + 1 for v in s))
                  for s in ref.simplices}
              and abs(arr(out[1])[0, 0] - ref.volume) < 1e-9,
              f"seed{seed} it{it}")
    for d in (3, 4):
        for it in range(40):
            P = rng.normal(size=(int(rng.integers(d + 2, 30)), d))
            ref = spatial.ConvexHull(P)
            ok, out = trycall("convhulln", [P], nout=3)
            good = ok and simplex_set(out[0]) == {
                tuple(sorted(int(v) + 1 for v in s))
                for s in ref.simplices} and abs(
                    arr(out[1])[0, 0] - ref.volume) < 1e-8
            if ok:  # info centroid inside hull, surface measure
                info = out[2].data[0][0]
                c = arr(info["Centroid"]).ravel()
                good = good and abs(
                    arr(info["SurfaceMeasure"])[0, 0] - ref.area) < 1e-8
                good = good and np.all(
                    ref.equations[:, :-1] @ c + ref.equations[:, -1]
                    <= 1e-9)
            check(f"convhulln{d}d", f"convhulln{d}d", good,
                  f"seed{seed} d{d} it{it}")
            if d == 3:
                ok, out = trycall("convhull", [P], nout=2)
                check("convhull3d", "convhull3d",
                      ok and simplex_set(out[0]) == {
                          tuple(sorted(int(v) + 1 for v in s))
                          for s in ref.simplices}
                      and abs(arr(out[1])[0, 0] - ref.volume) < 1e-8,
                      f"seed{seed} it{it}")
    # edge: duplicate, collinear, options, Simplify
    P = np.array([[0., 0], [1, 0], [0, 1], [1, 1], [0, 0]])
    ok, out = trycall("convhull", [P], nout=2)
    check("convhull-edge", "convhull-duplicate", ok, f"dup: {out}")
    P = np.array([[0., 0], [1, 0], [2, 0], [2, 1], [0, 1]])
    ok, out = trycall("convhull", [P, "Simplify", np.array([[0.]])],
                      nout=1)
    good = ok and set(arr(out).ravel().astype(int)) == {1, 2, 3, 4, 5}
    check("convhull-edge", "convhull-simplify-false", good,
          f"Simplify false: {out}")
    ok, out = trycall("convhulln", [P, mr.CellArray(
        [[np.array([[ord(c) for c in "Qt"]])]])], nout=1)
    check("convhull-edge", "convhulln-options", ok, f"options: {out}")
    P = np.array([[0., 0], [1, 0], [2, 0]])
    ok, out = trycall("convhull", [P], nout=2)
    check("convhull-edge", "convhull-collinear-error",
          not ok and isinstance(out, mr.EvalError), f"collinear: {out}")


# ------------------------------------------------------------- polyshape
def shoelace(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def perimeter_ref(P):
    return np.sum(np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1))


def centroid_ref(P):
    x, y = P[:, 0], P[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cr = x * yn - xn * y
    a2 = cr.sum()
    return np.array([np.sum((x + xn) * cr) / (3 * a2),
                     np.sum((y + yn) * cr) / (3 * a2)])


def shape_field(p, f):
    return arr(p.data[0][0][f])


def fuzz_polyshape(rng, seed):
    for it in range(150):
        m = int(rng.integers(3, 14))
        ang = (np.arange(m) + rng.uniform(0.1, 0.9, m)) / m * 2 * np.pi
        rad = rng.uniform(0.3, 3, m)
        P = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
        P = P + rng.normal(size=2) * 5
        if it % 3 == 1:
            P = P[::-1]                      # clockwise input
        if it % 7 == 6:
            P = np.vstack([P, P[:1]])        # closed repeat
        core = P[:-1] if it % 7 == 6 else P
        ok, p = trycall("polyshape", [P])
        good = ok
        if ok:
            good = (abs(shape_field(p, "Area")[0, 0]
                        - abs(shoelace(core))) < 1e-9
                    and abs(shape_field(p, "Perimeter")[0, 0]
                            - perimeter_ref(core)) < 1e-9
                    and close(shape_field(p, "Centroid"),
                              centroid_ref(core).reshape(1, 2), 1e-8)
                    and shape_field(p, "NumRegions")[0, 0] == 1)
        check("polyshape", "polyshape-measure", good,
              f"seed{seed} it{it}")
        ok, a = trycall("polyarea", [core[:, [0]].T, core[:, [1]].T])
        check("polyarea", "polyarea", ok and abs(
            arr(a)[0, 0] - abs(shoelace(core))) < 1e-9,
            f"seed{seed} it{it}")
        if ok and it % 5 == 0:
            okc, c = trycall("centroid", [p], nout=2)
            check("polyshape", "centroid-two-output",
                  okc and isinstance(c, tuple) and len(c) == 2
                  and close(np.column_stack([arr(c[0]), arr(c[1])]),
                            centroid_ref(core).reshape(1, 2), 1e-8),
                  f"centroid 2-out: {c}")
    # NaN-separated: two disjoint regions, and a hole
    outer = np.array([[0., 0], [4, 0], [4, 4], [0, 4]])
    hole = np.array([[1., 1], [2, 1], [2, 2], [1, 2]])
    for label, second, want_area, want_reg in [
            ("disjoint", hole + 10, 17.0, 2),
            ("hole-ccw", hole, 15.0, 1),
            ("hole-cw", hole[::-1], 15.0, 1)]:
        V = np.vstack([outer, [[np.nan, np.nan]], second])
        ok, p = trycall("polyshape", [V])
        good = ok and abs(shape_field(p, "Area")[0, 0] - want_area) < 1e-9 \
            and shape_field(p, "NumRegions")[0, 0] == want_reg
        check("polyshape-nan", f"polyshape-{label}", good,
              f"{label}: area={shape_field(p, 'Area') if ok else p} "
              f"want {want_area}")
        ok, a = trycall("polyarea", [V[:, [0]].T, V[:, [1]].T])
        check("polyarea-nan", f"polyarea-{label}",
              ok and abs(arr(a)[0, 0] - want_area) < 1e-9,
              f"{label}: {a} want {want_area}")
    # bowtie: MATLAB polyshape simplifies into two triangles
    ok, p = trycall("polyshape", [np.array([[0., 0], [2, 2], [0, 2],
                                            [2, 0]])])
    check("polyshape-edge", "polyshape-bowtie",
          ok and abs(shape_field(p, "Area")[0, 0] - 2.0) < 1e-9
          and shape_field(p, "NumRegions")[0, 0] == 2,
          f"bowtie: {p}")
    ok, p = trycall("polyshape", [])
    check("polyshape-edge", "polyshape-empty",
          ok and shape_field(p, "Area")[0, 0] == 0, f"empty: {p}")
    # cell-array boundaries form
    ok, p = trycall("polyshape", [
        mr.CellArray([[np.array([[0., 1, 2]]),
                       np.array([[2., 3, 4]])]]),
        mr.CellArray([[np.array([[0., 1, 0]]),
                       np.array([[1., 2, 1]])]])])
    check("polyshape-edge", "polyshape-cell-form",
          ok and abs(shape_field(p, "Area")[0, 0] - 2.0) < 1e-9,
          f"cell form: {p}")
    # name-value options
    ok, p = trycall("polyshape", [np.array([[0., 0], [1, 0], [2, 0],
                                            [2, 1], [0, 1]]),
                                  "KeepCollinearPoints",
                                  np.array([[1.]])])
    check("polyshape-edge", "polyshape-namevalue", ok,
          f"KeepCollinearPoints: {p}")
    # polyarea: matrix columns = one polygon per column; <3 points = 0
    X = np.array([[0., 0], [1, 2], [1, 2], [0, 0]])
    Y = np.array([[0., 0], [0, 0], [1, 1], [1, 1]])
    ok, a = trycall("polyarea", [X, Y])
    check("polyarea-edge", "polyarea-matrix-columns",
          ok and close(a, [[1.0, 2.0]]), f"matrix: {a}")
    ok, a = trycall("polyarea", [np.array([[0., 1]]),
                                 np.array([[0., 1]])])
    check("polyarea-edge", "polyarea-two-points",
          ok and arr(a)[0, 0] == 0, f"two points: {a}")
    # boolean ops on rectangles vs analytic overlap
    for it in range(60):
        a = rng.uniform(-2, 2, 4)
        b = rng.uniform(-2, 2, 4)
        A = np.array([[a[0], a[1]], [a[0] + abs(a[2]) + .1, a[1]],
                      [a[0] + abs(a[2]) + .1, a[1] + abs(a[3]) + .1],
                      [a[0], a[1] + abs(a[3]) + .1]])
        B = np.array([[b[0], b[1]], [b[0] + abs(b[2]) + .1, b[1]],
                      [b[0] + abs(b[2]) + .1, b[1] + abs(b[3]) + .1],
                      [b[0], b[1] + abs(b[3]) + .1]])
        pa, pb = call("polyshape", [A]), call("polyshape", [B])
        inter = (max(0, min(A[2, 0], B[2, 0]) - max(A[0, 0], B[0, 0]))
                 * max(0, min(A[2, 1], B[2, 1])
                       - max(A[0, 1], B[0, 1])))
        area_a = abs(shoelace(A)); area_b = abs(shoelace(B))
        for name, want in [("polyintersect", inter),
                           ("polyunion", area_a + area_b - inter)]:
            ok, p = trycall(name, [pa, pb])
            check("polybool", name,
                  ok and abs(shape_field(p, "Area")[0, 0] - want) < 1e-8,
                  f"seed{seed} it{it} {name}")


# ------------------------------------------------------------- inpolygon
def winding_in(q, rings):
    """Independent reference: total signed angle / 2pi, even-odd."""
    total = 0.0
    for ring in rings:
        for i in range(len(ring)):
            a = ring[i] - q
            b = ring[(i + 1) % len(ring)] - q
            total += math.atan2(a[0] * b[1] - a[1] * b[0],
                                a[0] * b[0] + a[1] * b[1])
    return abs(round(total / (2 * math.pi))) % 2 == 1


def fuzz_inpolygon(rng, seed):
    for it in range(80):
        m = int(rng.integers(3, 12))
        ang = np.sort(rng.uniform(0, 2 * np.pi, m))
        rad = rng.uniform(0.5, 2, m)
        P = np.column_stack([rad * np.cos(ang), rad * np.sin(ang)])
        Q = rng.normal(size=(25, 2)) * 1.5
        # skip near-boundary queries for the winding reference
        dmin = min(np.linalg.norm(Q[:, None, :] - P[None], axis=2)
                   .min(axis=1).min(), 1)
        ok, out = trycall("inpolygon", [Q[:, [0]], Q[:, [1]],
                                        P[:, [0]], P[:, [1]]], nout=2)
        good = ok
        if ok:
            got = np.asarray(out[0]).ravel()
            want = np.array([winding_in(q, [P]) for q in Q])
            near = np.array([
                min(np.linalg.norm(q - P[i]) for i in range(m)) < 1e-6
                for q in Q])
            good = bool(np.all(got[~near] == want[~near]))
        check("inpolygon", "inpolygon-values", good,
              f"seed{seed} it{it} dmin={dmin}")
    # shape preservation, boundary, hole, NaN/Inf query, empty
    sq = (np.array([[0., 1, 1, 0]]), np.array([[0., 0, 1, 1]]))
    ok, out = trycall("inpolygon", [np.array([[.5, 2, 0]]),
                                    np.array([[.5, 2, .5]]),
                                    sq[0], sq[1]], nout=2)
    check("inpolygon-edge", "inpolygon-row-shape",
          ok and np.asarray(out[0]).shape == (1, 3)
          and np.asarray(out[1]).shape == (1, 3),
          f"row query -> {np.asarray(out[0]).shape if ok else out}")
    ok, out = trycall("inpolygon", [np.array([[.5, 2], [0, .5]]),
                                    np.array([[.5, 2], [.5, 0]]),
                                    sq[0], sq[1]], nout=2)
    check("inpolygon-edge", "inpolygon-matrix-shape",
          ok and np.asarray(out[0]).shape == (2, 2),
          f"matrix query -> {np.asarray(out[0]).shape if ok else out}")
    ok, out = trycall("inpolygon", [np.array([[np.nan, np.inf, .5]]),
                                    np.array([[.5, .5, .5]]),
                                    sq[0], sq[1]], nout=2)
    check("inpolygon-edge", "inpolygon-nan-inf-query",
          ok and list(np.asarray(out[0]).ravel()) == [False, False, True],
          f"nan/inf query: {out}")
    ok, out = trycall("inpolygon", [np.empty((0, 0)), np.empty((0, 0)),
                                    sq[0], sq[1]], nout=2)
    check("inpolygon-edge", "inpolygon-empty-query",
          ok and np.asarray(out[0]).size == 0, f"empty: {out}")
    # hole ring via NaN
    xv = np.array([[0., 4, 4, 0, np.nan, 1, 2, 2, 1]])
    yv = np.array([[0., 0, 4, 4, np.nan, 1, 1, 2, 2]])
    ok, out = trycall("inpolygon", [np.array([[1.5, 3.0]]),
                                    np.array([[1.5, 3.0]]), xv, yv],
                      nout=2)
    check("inpolygon-edge", "inpolygon-hole",
          ok and list(np.asarray(out[0]).ravel()) == [False, True],
          f"hole: {out}")


# ------------------------------------------------------- pdist/squareform
def fuzz_pdist(rng, seed):
    metrics = ["euclidean", "squaredeuclidean", "cityblock",
               "chebyshev", "cosine", "correlation", "hamming",
               "jaccard", "spearman"]
    smap = {"squaredeuclidean": "sqeuclidean"}
    for it in range(60):
        X = rng.normal(size=(int(rng.integers(2, 12)),
                             int(rng.integers(1, 6))))
        if it % 4 == 3:
            X = (rng.random(X.shape) > 0.5).astype(float)
        for metric in metrics:
            ok, d = trycall("pdist", [X, metric])
            try:
                ref = sdist.pdist(X, smap.get(metric, metric))
                if metric == "jaccard":
                    # MathWorks: proportion of nonzero coordinates
                    # that differ (scipy uses set intersection of
                    # exact values, different for non-binary data)
                    iu = np.triu_indices(len(X), 1)
                    A, B = X[iu[0]], X[iu[1]]
                    ref = (np.sum((A != B) & ((A != 0) | (B != 0)),
                                  axis=1)
                           / np.maximum(np.sum((A != 0) | (B != 0),
                                               axis=1), 1))
                if metric == "spearman":
                    from scipy.stats import rankdata
                    ref = sdist.pdist(
                        np.apply_along_axis(rankdata, 1, X),
                        "correlation")
            except Exception:
                continue
            check("pdist", f"pdist-{metric}",
                  ok and close(d, ref.reshape(1, -1), 1e-8),
                  f"seed{seed} it{it} {metric}: {d if not ok else ''}")
        ok, d = trycall("pdist", [X, "minkowski", np.array([[3.]])])
        check("pdist", "pdist-minkowski",
              ok and close(d, sdist.pdist(X, "minkowski", p=3)
                           .reshape(1, -1), 1e-8), f"seed{seed} it{it}")
        # squareform roundtrip both ways
        d0 = sdist.pdist(X)
        ok, Z = trycall("squareform", [d0.reshape(1, -1)])
        check("squareform", "squareform-tomatrix",
              ok and close(Z, sdist.squareform(d0)), f"seed{seed} it{it}")
        ok, d1 = trycall("squareform", [sdist.squareform(d0)])
        check("squareform", "squareform-tovector",
              ok and close(d1, d0.reshape(1, -1)), f"seed{seed} it{it}")
        # pdist2
        Y = rng.normal(size=(5, X.shape[1]))
        ok, D = trycall("pdist2", [X, Y])
        check("pdist2", "pdist2",
              ok and close(D, sdist.cdist(X, Y), 1e-8),
              f"seed{seed} it{it}")
    # edge / documented forms
    ok, d = trycall("pdist", [np.array([[0., np.nan], [1, 1], [2, 2]])])
    check("pdist-edge", "pdist-nan-propagates",
          ok and np.isnan(arr(d)).any(), f"nan: {d}")
    ok, d = trycall("pdist", [np.array([[0., 0], [0, 0]]), "cosine"])
    check("pdist-edge", "pdist-cosine-zero-nan",
          ok and np.isnan(arr(d)).all(), f"cosine zero: {d}")
    for metric in ("seuclidean", "mahalanobis"):
        X = rng.normal(size=(8, 3))
        ok, d = trycall("pdist", [X, metric])
        ref = sdist.pdist(X, metric)
        check("pdist-edge", f"pdist-{metric}",
              ok and close(d, ref.reshape(1, -1), 1e-8),
              f"{metric}: {d}")
    ok, d = trycall("pdist", [np.array([[1., 2]])])
    check("pdist-edge", "pdist-single-row",
          ok and arr(d).size == 0, f"single row: {d}")
    ok, Z = trycall("squareform", [np.array([[0., 1, 99],
                                             [2, 0, 3],
                                             [99, 3, 0]])])
    check("squareform-edge", "squareform-asymmetric-errors",
          not ok, f"asymmetric silently -> {Z}")
    ok, d = trycall("squareform", [np.array([[0., 1], [1, 0]]),
                                   "tovector"])
    check("squareform-edge", "squareform-force-tovector",
          ok and close(d, [[1.0]]), f"tovector: {d}")
    ok, Z = trycall("squareform", [np.array([[5.]]), "tomatrix"])
    check("squareform-edge", "squareform-force-tomatrix",
          ok and close(Z, [[0, 5], [5, 0]]), f"tomatrix: {Z}")
    ok, D = trycall("pdist2", [np.array([[0., 0], [3, 4]]),
                               np.array([[0., 0]]),
                               "euclidean", "Smallest",
                               np.array([[1.]])], nout=2)
    check("pdist2-edge", "pdist2-smallest",
          ok and close(D[0], [[0.0]]) and close(D[1], [[1.0]]),
          f"Smallest: {D}")


# ------------------------------------------------------------ rectint etc
def fuzz_rectint(rng, seed):
    for it in range(120):
        m, n = int(rng.integers(1, 6)), int(rng.integers(1, 6))
        A = np.column_stack([rng.normal(size=(m, 2)) * 3,
                             rng.random((m, 2)) * 4])
        B = np.column_stack([rng.normal(size=(n, 2)) * 3,
                             rng.random((n, 2)) * 4])
        if it % 9 == 8:
            A[0, 2] = np.nan
        w = (np.minimum(A[:, [0]] + A[:, [2]], B[None, :, 0] + B[None, :, 2])
             - np.maximum(A[:, [0]], B[None, :, 0]))
        h = (np.minimum(A[:, [1]] + A[:, [3]], B[None, :, 1] + B[None, :, 3])
             - np.maximum(A[:, [1]], B[None, :, 1]))
        ref = np.maximum(w, 0) * np.maximum(h, 0)
        ok, out = trycall("rectint", [A, B])
        check("rectint", "rectint", ok and close(out, ref, 1e-10),
              f"seed{seed} it{it}")
    ok, out = trycall("rectint", [np.empty((0, 4)),
                                  np.array([[0., 0, 1, 1]])])
    check("rectint-edge", "rectint-empty",
          ok and arr(out).shape == (0, 1), f"empty A: {out}")
    # polyxpoly: random segment pairs vs analytic crossing
    for it in range(120):
        p = rng.normal(size=(2, 2)); q = rng.normal(size=(2, 2))
        ok, out = trycall("polyxpoly", [p[:, [0]].T, p[:, [1]].T,
                                        q[:, [0]].T, q[:, [1]].T],
                          nout=3)
        r, s = p[1] - p[0], q[1] - q[0]
        den = r[0] * s[1] - r[1] * s[0]
        want = []
        if abs(den) > 1e-12:
            t = ((q[0, 0] - p[0, 0]) * s[1]
                 - (q[0, 1] - p[0, 1]) * s[0]) / den
            u = ((q[0, 0] - p[0, 0]) * r[1]
                 - (q[0, 1] - p[0, 1]) * r[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                want = [p[0] + t * r]
        good = ok and arr(out[0]).size == len(want)
        if good and want:
            good = close(np.column_stack([arr(out[0]), arr(out[1])]),
                         np.array(want), 1e-8)
        check("polyxpoly", "polyxpoly", good, f"seed{seed} it{it}")


# ------------------------------------------- local-contract analysis names
def fuzz_analysis(rng, seed):
    for it in range(60):
        P = rng.normal(size=(int(rng.integers(4, 25)), 2))
        ref = spatial.Delaunay(P)
        ok, out = trycall("delaunayTriangulation", [P], nout=2)
        good = ok and simplex_set(out[0]) == {
            tuple(sorted(int(v) + 1 for v in s)) for s in ref.simplices}
        if ok:
            info = out[1].data[0][0]
            good = good and abs(arr(info["TotalArea"])[0, 0]
                                - spatial.ConvexHull(P).volume) < 1e-8
        check("delaunayTriangulation", "dt-local", good,
              f"seed{seed} it{it}")
        # voronoiDiagram clipped cells tile the box
        lo, hi = P.min(axis=0) - 1, P.max(axis=0) + 1
        bb = np.array([[lo[0], hi[0], lo[1], hi[1]]])
        ok, out = trycall("voronoiDiagram", [P, bb], nout=4)
        good = ok
        if ok:
            areas = arr(out[1]).ravel()
            box_area = (bb[0, 1] - bb[0, 0]) * (bb[0, 3] - bb[0, 2])
            good = abs(areas.sum() - box_area) < 1e-8 and (areas > 0).all()
            cents = arr(out[2])
            good = good and np.all(cents[:, 0] >= bb[0, 0] - 1e-9) \
                and np.all(cents[:, 0] <= bb[0, 1] + 1e-9) \
                and np.all(cents[:, 1] >= bb[0, 2] - 1e-9) \
                and np.all(cents[:, 1] <= bb[0, 3] + 1e-9)
        check("voronoiDiagram", "vd-local", good, f"seed{seed} it{it}")
    # MATLAB object forms (catalogued signature divergence)
    ok, out = trycall("delaunayTriangulation",
                      [np.array([[0., 0], [1, 0], [0, 1]]),
                       np.array([[1., 2, 3]])], nout=1)
    check("dt-matlab", "dt-connectivity-constructor",
          ok, f"dt(P,T): {out}")
    ok, out = trycall("voronoiDiagram",
                      [np.array([[0., 0], [1, 0], [0, 1], [1, 1]])],
                      nout=2)
    # MATLAB [V,R] = voronoiDiagram(dt): V vertices, R regions cell
    check("vd-matlab", "vd-matlab-form",
          ok and isinstance(out[1], mr.CellArray), f"vd 2-out: {out}")


def main():
    inventory()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        fuzz_delaunay(rng, seed)
        fuzz_voronoi(rng, seed)
        fuzz_convhull(rng, seed)
        fuzz_polyshape(rng, seed)
        fuzz_inpolygon(rng, seed)
        fuzz_pdist(rng, seed)
        fuzz_rectint(rng, seed)
        fuzz_analysis(rng, seed)
    total = sum(counts.values())
    print(f"TOTAL cases={total} mismatches={sum(bad.values())}")
    for sec in sorted(counts):
        print(f"  {sec}: {counts[sec]}")
    print("MISMATCH CLASSES:")
    for cls, n in bad.most_common():
        print(f"  {cls}: {n}  repro: {repro[cls]}")


if __name__ == "__main__":
    main()
