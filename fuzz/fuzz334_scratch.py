#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 334 Lane 2 scratch: COMPUTATIONAL GEOMETRY family fuzz.

Differential fuzzing, seeds 334334/2718/42, elementwise counts,
against scipy.spatial references, closed-form formulas and the
documented MathWorks contracts (delaunay/delaunayn/
delaunayTriangulation, voronoi/voronoin, convhull/convhulln,
polyshape + nsidedpoly, inpolygon, polyarea, pdist/pdist2/
squareform, dsearchn/tsearchn/pointLocation, circumcenter/
incenter, freeBoundary, boundary, polyxpoly, rectint, and the
documented names missing before ext_fuzz334: triangulation,
alphaShape and their method names, subtract/polybool/
polybuffer, poly2ccw/poly2cw/ispolycw, reducem/interpm,
overlaps).  Shape error or exception counts every reference
element bad; invalid input is one element and must raise
EvalError, never a raw Python error.

Conventions respected, not counted as defects: triangle/facet/
cell order is a set (canonicalised before comparison), hull
starting vertex is free (closed CCW ring compared as a set plus
closure/orientation/area), polyshape vertex starting point is
free, alphaSpectrum is checked by properties (sorted, contains
every Delaunay circumradius) since MathWorks does not fix
whether half edge lengths are listed, polybuffer arc vertices
are checked by the Steiner area formula with a discretisation
tolerance, interpm by segment-length/endpoint properties.
Sections named new_* are exactly the ext_fuzz334 names; the
before/after delta must equal their element count.
"""
import math
from collections import defaultdict

import numpy as np
from scipy.spatial import ConvexHull, Delaunay, Voronoi
from scipy.spatial.distance import cdist, pdist as sp_pdist

import mr

SEEDS = [334334, 2718, 42]
stats = defaultdict(lambda: [0, 0])
examples = defaultdict(list)


class It:
    def __init__(self, nout=1, seed=334):
        self._nout_stack = [nout]
        self._rng = np.random.default_rng(seed)
        self._rng_seed = seed


def call(name, args, nout=1, seed=334):
    if name not in mr.BUILTINS:
        raise mr.EvalError(f"undefined function: {name}")
    return mr.BUILTINS[name](It(nout, seed), list(args))


def record(section, n, bad, detail=""):
    stats[section][0] += n
    stats[section][1] += bad
    if bad and len(examples[section]) < 3:
        examples[section].append(detail)


def _bad_count(got, ref, tol):
    got = np.asarray(got, dtype=complex)
    ref = np.asarray(ref, dtype=complex)
    if got.shape != ref.shape:
        return max(ref.size, 1), f"shape {got.shape} ref {ref.shape}"
    bad = int(np.sum(~np.isclose(got, ref, rtol=0, atol=tol,
                                 equal_nan=True)))
    return bad, (f"got={got} ref={ref}" if bad else "")


def check(section, name, args, ref, nout=1, tol=1e-8):
    ref = np.asarray(ref, dtype=complex)
    n = max(ref.size, 1)
    try:
        got = call(name, args, nout)
        if nout > 1:
            got = got[0]
        bad, detail = _bad_count(got, ref, tol)
        record(section, n, bad, f"{name} {detail}" if bad else "")
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_multi(section, name, args, refs, tol=1e-8):
    refs = [np.asarray(r, dtype=complex) for r in refs]
    n = sum(max(r.size, 1) for r in refs)
    try:
        got = call(name, args, len(refs))
        if not isinstance(got, (list, tuple)):
            got = [got]
        bad, detail = 0, ""
        for g, r in zip(got, refs):
            b, d = _bad_count(g, r, tol)
            bad += b
            if b:
                detail = f"{name} {d}"
        if len(got) < len(refs):
            bad += sum(max(r.size, 1) for r in refs[len(got):])
        record(section, n, bad, detail)
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def check_invalid(section, name, args):
    if name not in mr.BUILTINS:
        record(section, 1, 1, f"{name} undefined")
        return
    try:
        call(name, args)
        record(section, 1, 1, f"{name} accepted invalid")
    except mr.EvalError:
        record(section, 1, 0)
    except Exception as e:  # noqa: BLE001
        record(section, 1, 1,
               f"{name} raw leak {type(e).__name__}: {e}")


def check_src(section, src, refs, tol=1e-8):
    n = sum(max(np.asarray(r).size, 1) for r in refs.values())
    try:
        env = mr.run_source(src).env
        bad, detail = 0, ""
        for var, ref in refs.items():
            if var not in env:
                bad += max(np.asarray(ref).size, 1)
                detail = f"{var} missing"
                continue
            b, d = _bad_count(env[var], ref, tol)
            bad += b
            if b:
                detail = f"{var} {d}"
        record(section, n, bad, detail)
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"SRC ERR {type(e).__name__}: {e} :: {src}")


def check_set(section, name, args, ref_rows, nout=1):
    """Rows compared as a set of sorted tuples (1-based indices)."""
    ref = sorted(tuple(sorted(int(v) for v in row))
                 for row in np.asarray(ref_rows).reshape(
                     -1, np.asarray(ref_rows).shape[-1]))
    n = max(sum(len(r) for r in ref), 1)
    try:
        got = call(name, args, nout)
        if nout > 1:
            got = got[0]
        got = np.asarray(got, dtype=float)
        if got.size == 0 and not ref:
            record(section, n, 0)
            return
        grows = sorted(tuple(sorted(int(round(v)) for v in row))
                       for row in got.reshape(-1, got.shape[1]))
        bad = 0 if grows == ref else n
        record(section, n, bad,
               f"{name} rows {grows[:4]} ref {ref[:4]}" if bad else "")
    except Exception as e:  # noqa: BLE001
        record(section, n, n, f"{name} ERR {type(e).__name__}: {e}")


def fmt(P):
    return "[" + ";".join(" ".join(repr(float(v)) for v in row)
                           for row in np.asarray(P, float)) + "]"


def ring_area(P):
    P = np.asarray(P, float)
    return 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1)
                              - np.roll(P[:, 0], -1) * P[:, 1]))


def ring_perim(P):
    P = np.asarray(P, float)
    return float(np.sum(np.linalg.norm(np.roll(P, -1, axis=0) - P,
                                       axis=1)))


def ring_centroid(P):
    P = np.asarray(P, float)
    x, y = P[:, 0], P[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cr = x * yn - xn * y
    a = 0.5 * np.sum(cr)
    return np.array([np.sum((x + xn) * cr) / (6 * a),
                     np.sum((y + yn) * cr) / (6 * a)])


def convex_poly(rng, n, centre, scale):
    th = np.sort(rng.uniform(0, 2 * np.pi, n))
    return centre + scale * np.column_stack([np.cos(th),
                                             0.7 * np.sin(th)])


def clip_convex(subject, clip):
    """Sutherland-Hodgman, clip CCW convex; reference only."""
    out = [tuple(p) for p in subject]
    m = len(clip)
    for i in range(m):
        a, b = clip[i], clip[(i + 1) % m]
        inp, out = out, []
        if not inp:
            break
        for j in range(len(inp)):
            cur, prv = inp[j], inp[j - 1]
            dc = np.cross(b - a, np.array(cur) - a)
            dp = np.cross(b - a, np.array(prv) - a)
            if dc >= -1e-12:
                if dp < -1e-12:
                    t = dp / (dp - dc)
                    out.append(tuple(np.array(prv)
                                     + t * (np.array(cur)
                                            - np.array(prv))))
                out.append(cur)
            elif dp >= -1e-12:
                t = dp / (dp - dc)
                out.append(tuple(np.array(prv)
                                 + t * (np.array(cur)
                                        - np.array(prv))))
    return np.array(out) if len(out) >= 3 else np.zeros((0, 2))


def in_ring(Q, P):
    """Ray casting + on-segment; reference only. Q (m,2), P ring."""
    Q = np.atleast_2d(np.asarray(Q, float))
    inside = np.zeros(len(Q), bool)
    on = np.zeros(len(Q), bool)
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        # on segment
        ab = b - a
        L2 = ab @ ab
        if L2 > 0:
            t = np.clip((Q - a) @ ab / L2, 0, 1)
            on |= np.linalg.norm(Q - (a + t[:, None] * ab),
                                 axis=1) < 1e-9
        cond = ((a[1] > Q[:, 1]) != (b[1] > Q[:, 1]))
        with np.errstate(divide='ignore', invalid='ignore'):
            xint = a[0] + (Q[:, 1] - a[1]) * (b[0] - a[0]) \
                / (b[1] - a[1])
        inside ^= cond & (Q[:, 0] < xint)
    return inside | on, on


def circumradius(P, tri):
    a, b, c = (P[tri[0]], P[tri[1]], P[tri[2]])
    la = np.linalg.norm(b - c)
    lb = np.linalg.norm(a - c)
    lc = np.linalg.norm(a - b)
    area2 = abs(np.cross(b - a, c - a))
    return la * lb * lc / (2 * area2) if area2 > 0 else np.inf


for seed in SEEDS:
    rng = np.random.default_rng(seed)

    # ---------------------------------------------- delaunay family
    for trial in range(6):
        P = rng.random((14, 2)) * 4
        tri = Delaunay(P)
        check_set("delaunay2d", "delaunay", [P],
                  tri.simplices + 1)
        check_set("delaunay2d", "delaunay",
                  [P[:, [0]], P[:, [1]]], tri.simplices + 1)
        check_set("delaunayn", "delaunayn", [P], tri.simplices + 1)
        P3 = rng.random((12, 3)) * 3
        check_set("delaunay3d", "delaunay", [P3],
                  Delaunay(P3).simplices + 1)
        P4 = rng.random((12, 4)) * 3
        check_set("delaunayn", "delaunayn", [P4],
                  Delaunay(P4).simplices + 1)

    # delaunayTriangulation documented object contract
    P = rng.random((10, 2)) * 3
    tri = Delaunay(P)
    check_src("dt_object",
              f"DT=delaunayTriangulation({fmt(P)});"
              "x=DT.Points; c=DT.ConnectivityList;",
              {"x": P, "c": np.sort(tri.simplices + 1, axis=1)})
    check_src("dt_object",
              "DT=delaunayTriangulation([0 0;1 0;0 1;1 1],"
              "[1 2;2 4]); x=DT.Points;",
              {"x": [[0, 0], [1, 0], [0, 1], [1, 1]]})

    # ------------------------------------------------ voronoi
    for trial in range(5):
        P = rng.random((9, 2)) * 4
        vor = Voronoi(P)
        ridges = vor.ridge_vertices
        finite = [r for r in ridges if -1 not in r]
        unbounded = [r for r in ridges if -1 in r]
        # [vx,vy]: one column per ridge, Inf endpoint if unbounded
        try:
            got = call("voronoi", [P[:, [0]], P[:, [1]]], nout=2)
            vx, vy = (np.asarray(g, float) for g in got)
            n = 2 * len(ridges) + 2
            bad = 0
            if vx.shape != (2, len(ridges)):
                bad = n
            else:
                ends = np.dstack([vx.T, vy.T])  # ridge, end, xy
                n_inf = int(np.sum(~np.isfinite(ends[:, :, 0])))
                if n_inf != len(unbounded):
                    bad += len(unbounded)
                ref_fin = sorted(
                    tuple(sorted([tuple(np.round(vor.vertices[r[0]], 8)),
                                  tuple(np.round(vor.vertices[r[1]],
                                                 8))]))
                    for r in finite)
                got_fin = []
                for e in ends:
                    if np.all(np.isfinite(e)):
                        got_fin.append(tuple(sorted(
                            [tuple(np.round(e[0], 8)),
                             tuple(np.round(e[1], 8))])))
                if sorted(got_fin) != ref_fin:
                    bad += 2 * len(finite)
            record("voronoi", n, min(bad, n),
                   f"vx shape {vx.shape} ridges {len(ridges)}")
        except Exception as e:  # noqa: BLE001
            record("voronoi", 2 * len(ridges) + 2,
                   2 * len(ridges) + 2, f"voronoi ERR {e}")
        # voronoin: V with Inf first row, C cells as sets
        try:
            V, C = call("voronoin", [P], nout=2)
            V = np.asarray(V, float)
            n = V.size if V.size else 1
            n = max((len(vor.vertices) + 1) * 2, 1)
            bad = 0
            if V.shape != (len(vor.vertices) + 1, 2) \
                    or not np.all(np.isinf(V[0])):
                bad = n
            else:
                b, _ = _bad_count(V[1:], vor.vertices, 1e-8)
                bad += b
                cells = C.data if hasattr(C, 'data') else C
                for i, reg_i in enumerate(vor.point_region):
                    ref = set()
                    for v in vor.regions[reg_i]:
                        ref.add(1 if v == -1 else v + 2)
                    cell = np.asarray(cells[i][0]
                                      if isinstance(cells[i], list)
                                      else cells[i], float).ravel()
                    if set(int(round(v)) for v in cell) != ref:
                        bad += max(len(ref), 1)
                n += sum(max(len(vor.regions[vor.point_region[i]]), 1)
                         for i in range(len(P)))
            record("voronoin", n, min(bad, n), f"V shape {V.shape}")
        except Exception as e:  # noqa: BLE001
            record("voronoin", 10, 10, f"voronoin ERR {e}")

    # ------------------------------------------------ convhull
    for trial in range(6):
        P = rng.random((16, 2)) * 5
        hull = ConvexHull(P)
        ref_k = set(int(v) + 1 for v in hull.vertices)
        try:
            k, av = call("convhull", [P], nout=2)
            k = np.asarray(k, float).ravel()
            n = len(ref_k) + 3
            bad = 0
            if set(int(round(v)) for v in k) != ref_k:
                bad += len(ref_k)
            if len(k) < 2 or k[0] != k[-1]:
                bad += 1  # closed ring
            ring = P[[int(round(v)) - 1 for v in k[:-1]]] \
                if len(k) > 1 else P[:0]
            if ring_area(ring) <= 0:
                bad += 1  # CCW
            b, _ = _bad_count(av, [[hull.volume]], 1e-8)
            bad += b
            record("convhull2d", n, min(bad, n), f"k={k}")
        except Exception as e:  # noqa: BLE001
            record("convhull2d", 8, 8, f"convhull ERR {e}")
        check("convhull2d", "convhull",
              [P[:, [0]], P[:, [1]]],
              np.asarray(call("convhull", [P])) if False else
              np.array([[1]]), nout=1, tol=0) \
            if False else None
        P3 = rng.random((14, 3)) * 4
        h3 = ConvexHull(P3)
        check_set("convhull3d", "convhull", [P3],
                  h3.simplices + 1, nout=2)
        try:
            _, av = call("convhull", [P3], nout=2)
            b, d = _bad_count(av, [[h3.volume]], 1e-8)
            record("convhull3d", 1, b, d)
        except Exception as e:  # noqa: BLE001
            record("convhull3d", 1, 1, f"convhull3 ERR {e}")
        # convhulln 2D edges + area, 4D facets + volume
        try:
            K, av = call("convhulln", [P], nout=2)
            K = np.asarray(K, float)
            ref_edges = set()
            verts = list(hull.vertices)
            for i in range(len(verts)):
                ref_edges.add(tuple(sorted(
                    [verts[i] + 1, verts[(i + 1) % len(verts)] + 1])))
            got_edges = set(tuple(sorted(int(round(v)) for v in row))
                            for row in K)
            n = 2 * len(ref_edges) + 1
            bad = 0 if got_edges == ref_edges else 2 * len(ref_edges)
            b, _ = _bad_count(av, [[hull.volume]], 1e-8)
            record("convhulln", n, min(bad + b, n),
                   f"K shape {K.shape}")
        except Exception as e:  # noqa: BLE001
            record("convhulln", 8, 8, f"convhulln ERR {e}")
        P4 = rng.random((14, 4)) * 3
        h4 = ConvexHull(P4)
        check_set("convhulln", "convhulln", [P4],
                  h4.simplices + 1, nout=2)
    # documented Simplify option
    check_src("convhull_options",
              "k=convhull([0 1 1 0 0.5],[0 0 1 1 0],"
              "'Simplify',true); n=numel(k);",
              {"n": [[5]]})

    # ------------------------------------------------ polyshape
    for trial in range(6):
        P = convex_poly(rng, 7, rng.random(2) * 2, 1.5)
        src = (f"pg=polyshape({fmt(P[:, [0]].T)},"
               f"{fmt(P[:, [1]].T)}); a=area(pg); p=perimeter(pg);"
               "c=centroid(pg); nr=pg.NumRegions; nh=pg.NumHoles;")
        check_src("polyshape", src,
                  {"a": [[abs(ring_area(P))]],
                   "p": [[ring_perim(P)]],
                   "c": [ring_centroid(P)],
                   "nr": [[1]], "nh": [[0]]}, tol=1e-8)
        # rotate/scale/translate about centroid (documented)
        cen = ring_centroid(P)
        src = (f"pg=polyshape({fmt(P[:, [0]].T)},"
               f"{fmt(P[:, [1]].T)});"
               "q=rotate(pg,37); a=area(q); c=centroid(q);"
               "q2=scale(pg,2.5); a2=area(q2);"
               "q3=translate(pg,[3 -1]); c3=centroid(q3);")
        check_src("polyshape_xform", src,
                  {"a": [[abs(ring_area(P))]], "c": [cen],
                   "a2": [[6.25 * abs(ring_area(P))]],
                   "c3": [cen + [3, -1]]}, tol=1e-7)
    # hole + two regions + bowtie simplify + nsidedpoly
    check_src("polyshape",
              "pg=polyshape([0 4 4 0 nan 1 2 2 1],"
              "[0 0 4 4 nan 1 1 2 2]); a=area(pg); p=perimeter(pg);"
              "nr=pg.NumRegions; nh=pg.NumHoles; c=centroid(pg);",
              {"a": [[15]], "p": [[20]], "nr": [[1]], "nh": [[1]],
               "c": [[(16 * 2 - 1 * 1.5) / 15] * 2]}, tol=1e-9)
    check_src("polyshape",
              "pg=polyshape({[0 1 1 0],[2 4 4 2]},"
              "{[0 0 1 1],[0 0 1 1]}); a=area(pg);"
              "nr=numregions(pg); nb=numboundaries(pg);",
              {"a": [[3]], "nr": [[2]], "nb": [[2]]})
    check_src("polyshape",
              "pg=polyshape([0 2 0 2],[0 0 2 2]); a=area(pg);"
              "nr=pg.NumRegions;",
              {"a": [[2]], "nr": [[2]]})
    for nn, rad in [(3, 1.0), (6, 2.0), (8, 0.5)]:
        area_ref = 0.5 * nn * rad ** 2 * math.sin(2 * math.pi / nn)
        check_src("nsidedpoly",
                  f"pg=nsidedpoly({nn},'Radius',{rad}); a=area(pg);"
                  "s=numsides(pg);",
                  {"a": [[area_ref]], "s": [[nn]]}, tol=1e-9)
    check_src("nsidedpoly",
              "pg=nsidedpoly(6,'SideLength',2,'Center',[1 1]);"
              "a=area(pg); c=centroid(pg);",
              {"a": [[6 * math.sqrt(3)]], "c": [[1, 1]]}, tol=1e-9)
    # polyshape boolean documented methods
    for trial in range(5):
        A = convex_poly(rng, 6, np.array([0.0, 0.0]), 2.0)
        B = convex_poly(rng, 6, np.array([1.2, 0.4]), 2.0)
        inter = clip_convex(A, B)
        ia = abs(ring_area(inter)) if len(inter) else 0.0
        aa, ba = abs(ring_area(A)), abs(ring_area(B))
        base = (f"a=polyshape({fmt(A[:, [0]].T)},{fmt(A[:, [1]].T)});"
                f"b=polyshape({fmt(B[:, [0]].T)},{fmt(B[:, [1]].T)});")
        check_src("polyshape_bool",
                  base + "c=intersect(a,b); x=area(c);",
                  {"x": [[ia]]}, tol=1e-7)
        check_src("polyshape_bool",
                  base + "c=union(a,b); x=area(c);",
                  {"x": [[aa + ba - ia]]}, tol=1e-7)
        check_src("polyshape_bool",
                  base + "c=xor(a,b); x=area(c);",
                  {"x": [[aa + ba - 2 * ia]]}, tol=1e-7)
        check_src("polyshape_bool",
                  base + "c=buffer(a,0.5); x=area(c);",
                  {"x": [[aa + ring_perim(A) * 0.5
                          + math.pi * 0.25]]}, tol=2e-3)

    # ------------------------------------------------ inpolygon
    for trial in range(6):
        P = convex_poly(rng, 8, np.array([0.0, 0.0]), 2.0)
        Q = rng.random((40, 2)) * 6 - 3
        Q[:4] = P[:4]                      # on vertices
        Q[4] = 0.5 * (P[0] + P[1])         # on edge
        ref_in, ref_on = in_ring(Q, P)
        check_multi("inpolygon", "inpolygon",
                    [Q[:, [0]], Q[:, [1]],
                     P[:, [0]], P[:, [1]]],
                    [ref_in.reshape(-1, 1).astype(float),
                     ref_on.reshape(-1, 1).astype(float)], tol=0)
        # NaN-separated hole: in = outer and not hole interior
        H = convex_poly(rng, 5, np.array([0.0, 0.0]), 0.7)
        xv = np.concatenate([P[:, 0], [np.nan], H[:, 0]])
        yv = np.concatenate([P[:, 1], [np.nan], H[:, 1]])
        in_o, on_o = in_ring(Q, P)
        in_h, on_h = in_ring(Q, H)
        # documented even-odd rule across NaN-separated rings
        ref_on = on_o | on_h
        ref_in = ((in_o & ~on_o) ^ (in_h & ~on_h)) | ref_on
        check_multi("inpolygon_hole", "inpolygon",
                    [Q[:, [0]], Q[:, [1]],
                     xv.reshape(-1, 1), yv.reshape(-1, 1)],
                    [ref_in.reshape(-1, 1).astype(float),
                     ref_on.reshape(-1, 1).astype(float)], tol=0)
        # isinterior shape preservation (row in, row out)
        src = (f"pg=polyshape({fmt(P[:, [0]].T)},"
               f"{fmt(P[:, [1]].T)});"
               f"[inn,onn]=isinterior(pg,{fmt(Q[:6, [0]].T)},"
               f"{fmt(Q[:6, [1]].T)});")
        ri, ro = in_ring(Q[:6], P)
        check_src("isinterior_shape", src,
                  {"inn": [ri.astype(float)],
                   "onn": [ro.astype(float)]}, tol=0)

    # ------------------------------------------------ polyarea
    for trial in range(6):
        P = convex_poly(rng, 7, np.zeros(2), 2.0)
        check("polyarea", "polyarea",
              [P[:, [0]], P[:, [1]]], [[abs(ring_area(P))]])
        check("polyarea", "polyarea",
              [P[::-1, [0]], P[::-1, [1]]], [[abs(ring_area(P))]])
        M = np.column_stack([P[:, 0], 2 * P[:, 0]])
        N = np.column_stack([P[:, 1], P[:, 1]])
        check("polyarea", "polyarea", [M, N],
              [[abs(ring_area(P)), 2 * abs(ring_area(P))]])

    # ------------------------------------------------ pdist family
    for trial in range(4):
        X = rng.random((9, 4)) * 3 + 0.5
        for metric, sp in [("euclidean", "euclidean"),
                           ("squaredeuclidean", "sqeuclidean"),
                           ("cityblock", "cityblock"),
                           ("chebyshev", "chebyshev"),
                           ("cosine", "cosine"),
                           ("correlation", "correlation")]:
            check("pdist", "pdist", [X, metric],
                  sp_pdist(X, sp).reshape(1, -1), tol=1e-9)
        check("pdist", "pdist", [X, "minkowski", np.array([[3.0]])],
              sp_pdist(X, "minkowski", p=3).reshape(1, -1), tol=1e-9)
        Xb = (rng.random((8, 6)) > 0.5).astype(float)
        for metric in ("hamming", "jaccard"):
            check("pdist", "pdist", [Xb, metric],
                  sp_pdist(Xb, metric).reshape(1, -1), tol=1e-9)
        d = sp_pdist(X)
        check("squareform", "squareform", [d.reshape(1, -1)],
              cdist(X, X), tol=1e-9)
        check("squareform", "squareform",
              [cdist(X, X), "tovector"], d.reshape(1, -1), tol=1e-9)
        Y = rng.random((5, 4)) * 3
        check("pdist2", "pdist2", [X, Y], cdist(X, Y), tol=1e-9)
        check("pdist2", "pdist2", [X, Y, "cityblock"],
              cdist(X, Y, "cityblock"), tol=1e-9)
        D = cdist(X, Y)
        idx = np.argsort(D, axis=0)[:3]
        check_multi("pdist2_smallest", "pdist2",
                    [X, Y, "euclidean", "Smallest", np.array([[3.0]])],
                    [np.take_along_axis(D, idx, axis=0),
                     idx + 1], tol=1e-9)
    check_src("pdist_custom",
              "d=pdist([0 0;3 4;6 0],@(x,y) abs(x(1)-y(1))+"
              "abs(x(2)-y(2)));",
              {"d": [[7, 6, 7]]})

    # ------------------------------------- search / location family
    for trial in range(5):
        P = rng.random((12, 2)) * 4
        tri = Delaunay(P)
        T = tri.simplices + 1
        Q = rng.random((25, 2)) * 5 - 0.5
        # dsearchn
        D = cdist(Q, P)
        check_multi("dsearchn", "dsearchn", [P, Q],
                    [(np.argmin(D, axis=1) + 1).reshape(-1, 1),
                     np.min(D, axis=1).reshape(-1, 1)], tol=1e-9)
        check_multi("dsearchn", "dsearchn",
                    [P, T.astype(float), Q],
                    [(np.argmin(D, axis=1) + 1).reshape(-1, 1),
                     np.min(D, axis=1).reshape(-1, 1)], tol=1e-9)
        # tsearchn / pointLocation: NaN outside (documented)
        simp = tri.find_simplex(Q)
        bary = np.full((len(Q), 3), np.nan)
        for i, s in enumerate(simp):
            if s >= 0:
                tr = tri.transform[s]
                b = tr[:2] @ (Q[i] - tr[2])
                bary[i] = [b[0], b[1], 1 - b.sum()]
        ref_t = np.where(simp >= 0, simp + 1, np.nan).reshape(-1, 1)
        # barycentric column order follows T row order; compare
        # sorted bary + index set membership via reconstruction:
        # use index only where the found simplex is unique, and
        # sorted barycentric coordinates everywhere.
        try:
            t, b = call("tsearchn", [P, T.astype(float), Q], nout=2)
            t = np.asarray(t, float).ravel()
            b = np.asarray(b, float)
            n = len(Q) * 4
            bad = int(np.sum(~((np.isnan(t) & np.isnan(ref_t.ravel()))
                               | (t == ref_t.ravel()))))
            bad += int(np.sum(~np.isclose(
                np.sort(b, axis=1), np.sort(bary, axis=1),
                atol=1e-8, equal_nan=True)))
            record("tsearchn", n, min(bad, n), f"t={t[:5]}")
        except Exception as e:  # noqa: BLE001
            record("tsearchn", len(Q) * 4, len(Q) * 4,
                   f"tsearchn ERR {e}")
        try:
            t, b = call("pointLocation",
                        [P, T.astype(float), Q], nout=2)
            t = np.asarray(t, float).ravel()
            n = len(Q)
            bad = int(np.sum(~((np.isnan(t) & np.isnan(ref_t.ravel()))
                               | (t == ref_t.ravel()))))
            record("pointLocation", n, bad,
                   f"outside t={t[np.isnan(ref_t.ravel())][:5]}")
        except Exception as e:  # noqa: BLE001
            record("pointLocation", len(Q), len(Q),
                   f"pointLocation ERR {e}")
        # circumcenter / incenter closed form
        cc = []
        ic = []
        for s in tri.simplices:
            a, bb, c = P[s[0]], P[s[1]], P[s[2]]
            d = 2 * np.cross(bb - a, c - a)
            ux = ((np.sum(bb ** 2) - np.sum(a ** 2)) * (c[1] - a[1])
                  - (np.sum(c ** 2) - np.sum(a ** 2))
                  * (bb[1] - a[1])) / d
            uy = ((np.sum(c ** 2) - np.sum(a ** 2)) * (bb[0] - a[0])
                  - (np.sum(bb ** 2) - np.sum(a ** 2))
                  * (c[0] - a[0])) / d
            cc.append([ux, uy])
            la = np.linalg.norm(bb - c)
            lb = np.linalg.norm(a - c)
            lc = np.linalg.norm(a - bb)
            ic.append((la * a + lb * bb + lc * c) / (la + lb + lc))
        cc = np.array(cc)
        ic = np.array(ic)
        R = np.linalg.norm(cc - P[tri.simplices[:, 0]], axis=1)
        check_multi("circumcenter", "circumcenter",
                    [P, T.astype(float)], [cc, R.reshape(-1, 1)],
                    tol=1e-7)
        areas = np.abs(np.cross(P[tri.simplices[:, 1]]
                                - P[tri.simplices[:, 0]],
                                P[tri.simplices[:, 2]]
                                - P[tri.simplices[:, 0]])) / 2
        per = np.array([ring_perim(P[s]) for s in tri.simplices])
        check_multi("incenter", "incenter",
                    [P, T.astype(float)],
                    [ic, (2 * areas / per).reshape(-1, 1)], tol=1e-7)
        # freeBoundary (P,T) form: hull edges as a set
        hull = ConvexHull(P)
        verts = list(hull.vertices)
        ref_edges = [tuple(sorted([verts[i] + 1,
                                    verts[(i + 1) % len(verts)] + 1]))
                     for i in range(len(verts))]
        check_set("freeBoundary", "freeBoundary",
                  [P, T.astype(float)], np.array(ref_edges))
        # boundary(P,s): s=0 hull, s=1 tighter, closed subset ring
        for s in (0.0, 0.5, 1.0):
            try:
                k, v = call("boundary",
                            [P, np.array([[s]])], nout=2)
                k = np.asarray(k, float).ravel()
                n = 4
                bad = 0
                if len(k) < 4 or k[0] != k[-1]:
                    bad += 1
                if not set(int(round(x)) for x in k) \
                        <= set(range(1, len(P) + 1)):
                    bad += 1
                av = float(np.asarray(v).ravel()[0])
                if s == 0 and abs(av - hull.volume) > 1e-8:
                    bad += 1
                if av > hull.volume + 1e-8 or av <= 0:
                    bad += 1
                record("boundary_pts", n, bad, f"s={s} k={k} v={av}")
            except Exception as e:  # noqa: BLE001
                record("boundary_pts", 4, 4, f"boundary ERR {e}")

    # polyxpoly / rectint
    for trial in range(8):
        A = rng.random((6, 2)) * 4
        B = rng.random((6, 2)) * 4
        pts = []
        for i in range(5):
            for j in range(5):
                p, r = A[i], A[i + 1] - A[i]
                q, s = B[j], B[j + 1] - B[j]
                den = np.cross(r, s)
                if abs(den) < 1e-12:
                    continue
                t = np.cross(q - p, s) / den
                u = np.cross(q - p, r) / den
                if 0 <= t <= 1 and 0 <= u <= 1:
                    pts.append(p + t * r)
        try:
            xi, yi = call("polyxpoly",
                          [A[:, [0]], A[:, [1]],
                           B[:, [0]], B[:, [1]]], nout=2)
            got = sorted((round(float(x), 7), round(float(y), 7))
                         for x, y in zip(np.asarray(xi).ravel(),
                                         np.asarray(yi).ravel()))
            ref = sorted((round(float(p[0]), 7),
                          round(float(p[1]), 7)) for p in pts)
            n = max(2 * len(ref), 1)
            record("polyxpoly", n, 0 if got == ref else n,
                   f"got {got} ref {ref}")
        except Exception as e:  # noqa: BLE001
            record("polyxpoly", max(2 * len(pts), 1),
                   max(2 * len(pts), 1), f"polyxpoly ERR {e}")
        ra = np.concatenate([rng.random(2) * 3,
                             rng.random(2) * 2 + 0.5])
        rb = np.concatenate([rng.random(2) * 3,
                             rng.random(2) * 2 + 0.5])
        ox = max(0.0, min(ra[0] + ra[2], rb[0] + rb[2])
                 - max(ra[0], rb[0]))
        oy = max(0.0, min(ra[1] + ra[3], rb[1] + rb[3])
                 - max(ra[1], rb[1]))
        check("rectint", "rectint",
              [ra.reshape(1, -1), rb.reshape(1, -1)], [[ox * oy]])

    # ============================ NEW NAMES (ext_fuzz334) =====
    for trial in range(5):
        P = rng.random((12, 2)) * 4
        tri = Delaunay(P)
        T = (tri.simplices + 1).astype(float)
        hull = ConvexHull(P)
        radii = np.array([circumradius(P, s)
                          for s in tri.simplices])
        ref_edges = sorted(set(
            tuple(sorted(e)) for s in tri.simplices + 1
            for e in [(s[0], s[1]), (s[1], s[2]), (s[2], s[0])]))
        ea_refs = [set(j + 1 for j, s in enumerate(tri.simplices + 1)
                       if e[0] in s and e[1] in s)
                   for e in ref_edges[:6]]
        va_refs = [set(j + 1 for j, s in enumerate(tri.simplices + 1)
                       if i + 1 in s) for i in range(6)]
        ids = np.arange(1, len(T) + 1).reshape(-1, 1).astype(float)
        B = rng.random((len(T), 3))
        B = B / B.sum(axis=1, keepdims=True)
        Cref = np.einsum('ij,ijk->ik', B, P[tri.simplices])
        Q = rng.random((15, 2)) * 4
        D = cdist(Q, P)
        simp = tri.find_simplex(Q)
        verts = list(hull.vertices)
        hull_edges = set(tuple(sorted(
            [verts[i] + 1, verts[(i + 1) % len(verts)] + 1]))
            for i in range(len(verts)))
        Qa = np.vstack([P[:5], [[100.0, 100.0]], [P.mean(axis=0)]])
        ref_in_a = np.array(
            [1, 1, 1, 1, 1, 0,
             1 if tri.find_simplex(P.mean(axis=0)) >= 0 else 0],
            float).reshape(-1, 1)
        # triangulation object + attachments + edges
        check_src("new_triangulation",
                  f"TR=triangulation({fmt(T)},{fmt(P)});"
                  "x=TR.Points; c=TR.ConnectivityList;",
                  {"x": P, "c": T})
        check_src("new_alphaShape",
                  f"shp=alphaShape({fmt(P)},inf); x=shp.Points;"
                  "a=shp.Alpha;",
                  {"x": P, "a": [[np.inf]]})
        try:
            TR = call("triangulation", [T, P])
        except Exception:
            TR = None
        # edges
        n = 2 * len(ref_edges)
        try:
            E = np.asarray(call("edges", [TR]), float)
            got = sorted(tuple(int(round(v)) for v in row)
                         for row in E)
            record("new_edges", n,
                   0 if got == [tuple(e) for e in ref_edges] else n,
                   f"E shape {E.shape}")
        except Exception as e:  # noqa: BLE001
            record("new_edges", n, n, f"edges ERR {e}")
        # edgeAttachments / vertexAttachments as cell sets
        for sec, name, qargs, refs in [
                ("new_edgeAttachments", "edgeAttachments",
                 [TR, np.array(ref_edges[:6], float)], ea_refs),
                ("new_vertexAttachments", "vertexAttachments",
                 [TR, np.arange(1, 7).reshape(-1, 1).astype(float)],
                 va_refs)]:
            n = sum(max(len(r), 1) for r in refs)
            try:
                cells_obj = call(name, qargs)
                cells = cells_obj.data \
                    if hasattr(cells_obj, 'data') else cells_obj
                bad = 0
                for i, ref in enumerate(refs):
                    cell = np.asarray(
                        cells[i][0] if isinstance(cells[i], list)
                        else cells[i], float).ravel()
                    if set(int(round(v)) for v in cell) != ref:
                        bad += max(len(ref), 1)
                record(sec, n, bad, "")
            except Exception as e:  # noqa: BLE001
                record(sec, n, n, f"{name} ERR {e}")
        check("new_barycentric", "barycentricToCartesian",
              [TR, ids, B], Cref, tol=1e-9)
        check("new_barycentric", "cartesianToBarycentric",
              [TR, ids, Cref], B, tol=1e-9)
        check_multi("new_nearestNeighbor", "nearestNeighbor",
                    [TR, Q],
                    [(np.argmin(D, axis=1) + 1).reshape(-1, 1),
                     np.min(D, axis=1).reshape(-1, 1)], tol=1e-9)
        check("new_isInterior", "isInterior", [TR, Q],
              (simp >= 0).astype(float).reshape(-1, 1), tol=0)
        n = len(hull.vertices) + 2
        try:
            k, av = call("convexHull", [TR], nout=2)
            k = np.asarray(k, float).ravel()
            bad = 0
            if set(int(round(v)) for v in k) \
                    != set(int(v) + 1 for v in hull.vertices):
                bad += len(hull.vertices)
            if len(k) < 2 or k[0] != k[-1]:
                bad += 1
            b, _ = _bad_count(av, [[hull.volume]], 1e-8)
            record("new_convexHull", n, min(bad + b, n), f"k={k}")
        except Exception as e:  # noqa: BLE001
            record("new_convexHull", n, n, f"convexHull ERR {e}")
        # alphaShape: alpha=inf hull, spectrum/critical properties
        try:
            shp = call("alphaShape", [P, np.array([[np.inf]])])
        except Exception:
            shp = None
        n = 2 * len(hull_edges)
        try:
            F = np.asarray(call("boundaryFacets", [shp]), float)
            got = set(tuple(sorted(int(round(v)) for v in row))
                      for row in F)
            record("new_boundaryFacets", n,
                   0 if got == hull_edges else n, f"F={F}")
        except Exception as e:  # noqa: BLE001
            record("new_boundaryFacets", n, n,
                   f"boundaryFacets ERR {e}")
        try:
            k, av = call("convexHull", [shp], nout=2)
            b, d = _bad_count(av, [[hull.volume]], 1e-8)
            record("new_convexHull", 1, b, d)
        except Exception as e:  # noqa: BLE001
            record("new_convexHull", 1, 1, f"convexHull ERR {e}")
        check("new_isInterior", "isInterior", [shp, Qa],
              ref_in_a, tol=0)
        n = len(radii) + 2
        try:
            spec = np.asarray(call("alphaSpectrum", [shp]),
                              float).ravel()
            bad = 0
            if np.any(np.diff(spec) < -1e-12):
                bad += 1
            for r in radii:
                if not np.any(np.isclose(spec, r, atol=1e-9)):
                    bad += 1
            if not np.isclose(spec[-1], radii.max(), atol=1e-9):
                bad += 1
            record("new_alphaSpectrum", n, min(bad, n),
                   f"spec={spec}")
        except Exception as e:  # noqa: BLE001
            record("new_alphaSpectrum", n, n,
                   f"alphaSpectrum ERR {e}")
        n = 3
        try:
            ca_all = float(np.asarray(call(
                "criticalAlpha", [shp, "all-points"])).ravel()[0])
            ca_one = float(np.asarray(call(
                "criticalAlpha", [shp, "one-region"])).ravel()[0])
            bad = int(not (0 < ca_all <= ca_one + 1e-12))
            bad += int(not (ca_one <= radii.max() + 1e-12))
            shp2 = call("alphaShape", [P, np.array([[ca_one]])])
            inn = np.asarray(call("isInterior", [shp2, P]),
                             float).ravel()
            bad += int(not np.all(inn > 0))
            record("new_criticalAlpha", n, bad,
                   f"all={ca_all} one={ca_one}")
        except Exception as e:  # noqa: BLE001
            record("new_criticalAlpha", n, n,
                   f"criticalAlpha ERR {e}")
        # area/perimeter on alphaShape: documented method form,
        # existing name dispatch (NOT a new-name section)
        check_src("alpha_area_method",
                  f"shp=alphaShape({fmt(P)},inf); a=area(shp);"
                  "p=perimeter(shp);",
                  {"a": [[hull.volume]],
                   "p": [[ring_perim(P[hull.vertices])]]}, tol=1e-7)
    # faceNormal / vertexNormal / featureEdges on a 3D surface
    P3 = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                   [0.5, 0.5, 1]], float)
    T3 = np.array([[1, 2, 5], [2, 3, 5], [3, 4, 5], [4, 1, 5],
                   [1, 3, 2], [1, 4, 3]], float)
    try:
        TR = call("triangulation", [T3, P3])
        ref_n = []
        for s in T3.astype(int) - 1:
            nrm = np.cross(P3[s[1]] - P3[s[0]], P3[s[2]] - P3[s[0]])
            ref_n.append(nrm / np.linalg.norm(nrm))
        check("new_faceNormal", "faceNormal", [TR],
              np.array(ref_n), tol=1e-9)
        check("new_faceNormal", "faceNormal",
              [TR, np.array([[2.0]])], np.array(ref_n)[[1]], tol=1e-9)
        vn = np.zeros_like(P3)
        for s, nrm in zip(T3.astype(int) - 1, ref_n):
            for v in s:
                vn[v] += nrm
        vn = vn / np.linalg.norm(vn, axis=1, keepdims=True)
        check("new_vertexNormal", "vertexNormal", [TR], vn, tol=1e-9)
        # featureEdges with 90deg: only edges between faces whose
        # normals differ by > 90deg, plus boundary edges
        from collections import defaultdict as _dd
        emap = _dd(list)
        for fi, s in enumerate(T3.astype(int)):
            for e in [(s[0], s[1]), (s[1], s[2]), (s[2], s[0])]:
                emap[tuple(sorted(e))].append(fi)
        ref_fe = []
        for e, fs in emap.items():
            if len(fs) == 1:
                ref_fe.append(e)
            elif np.degrees(np.arccos(np.clip(
                    ref_n[fs[0]] @ ref_n[fs[1]], -1, 1))) > 90:
                ref_fe.append(e)
        check_set("new_featureEdges", "featureEdges",
                  [TR, np.array([[90.0]])], np.array(ref_fe))
    except Exception as e:  # noqa: BLE001
        for sec, nn in [("new_faceNormal", 21),
                        ("new_vertexNormal", 15),
                        ("new_featureEdges", 8)]:
            record(sec, nn, nn, f"3D TR ERR {e}")
    # subtract / polybool / overlaps / polybuffer
    for trial in range(5):
        A = convex_poly(rng, 6, np.array([0.0, 0.0]), 2.0)
        B = convex_poly(rng, 6, np.array([1.2, 0.4]), 2.0)
        inter = clip_convex(A, B)
        ia = abs(ring_area(inter)) if len(inter) else 0.0
        aa, ba = abs(ring_area(A)), abs(ring_area(B))
        base = (f"a=polyshape({fmt(A[:, [0]].T)},{fmt(A[:, [1]].T)});"
                f"b=polyshape({fmt(B[:, [0]].T)},{fmt(B[:, [1]].T)});")
        check_src("new_subtract",
                  base + "c=subtract(a,b); x=area(c);",
                  {"x": [[aa - ia]]}, tol=1e-7)
        check_src("new_overlaps", base + "x=overlaps(a,b);",
                  {"x": [[1.0 if ia > 0 else 0.0]]}, tol=0)
        for op, ref in [("intersection", ia),
                        ("union", aa + ba - ia),
                        ("subtraction", aa - ia),
                        ("xor", aa + ba - 2 * ia)]:
            src = (f"[x,y]=polybool('{op}',{fmt(A[:, [0]].T)},"
                   f"{fmt(A[:, [1]].T)},{fmt(B[:, [0]].T)},"
                   f"{fmt(B[:, [1]].T)}); a=polyarea(x,y);")
            # polyarea of NaN-separated result is not the boolean
            # area in general; measure via polyshape instead
            src = (f"[x,y]=polybool('{op}',{fmt(A[:, [0]].T)},"
                   f"{fmt(A[:, [1]].T)},{fmt(B[:, [0]].T)},"
                   f"{fmt(B[:, [1]].T)}); pg=polyshape(x,y);"
                   "a=area(pg);")
            check_src("new_polybool", src, {"a": [[ref]]}, tol=1e-7)
        check_src("new_polybuffer",
                  base + "c=polybuffer(a,0.5); x=area(c);",
                  {"x": [[aa + ring_perim(A) * 0.5
                          + math.pi * 0.25]]}, tol=2e-3)
        # numeric polybuffer form [xb,yb]
        src = (f"[xb,yb]=polybuffer({fmt(A[:, [0]].T)},"
               f"{fmt(A[:, [1]].T)},0.5); pg=polyshape(xb,yb);"
               "x=area(pg);")
        check_src("new_polybuffer", src,
                  {"x": [[aa + ring_perim(A) * 0.5
                          + math.pi * 0.25]]}, tol=2e-3)
    # subtract with hole result (B strictly inside A)
    check_src("new_subtract",
              "a=polyshape([0 4 4 0],[0 0 4 4]);"
              "b=polyshape([1 2 2 1],[1 1 2 2]);"
              "c=subtract(a,b); x=area(c); nh=c.NumHoles;",
              {"x": [[15]], "nh": [[1]]}, tol=1e-9)
    # poly2ccw / poly2cw / ispolycw
    for trial in range(4):
        P = convex_poly(rng, 6, np.zeros(2), 2.0)  # CCW
        check("new_ispolycw", "ispolycw",
              [P[:, [0]], P[:, [1]]], [[0.0]], tol=0)
        check("new_ispolycw", "ispolycw",
              [P[::-1, [0]], P[::-1, [1]]], [[1.0]], tol=0)
        try:
            x, y = call("poly2cw", [P[:, [0]], P[:, [1]]], nout=2)
            ring = np.column_stack([np.asarray(x).ravel(),
                                    np.asarray(y).ravel()])
            n = 2
            bad = int(ring_area(ring) >= 0) \
                + int(abs(abs(ring_area(ring))
                          - abs(ring_area(P))) > 1e-9)
            record("new_poly2cw", n, bad, f"area {ring_area(ring)}")
            x, y = call("poly2ccw",
                        [P[::-1, [0]], P[::-1, [1]]], nout=2)
            ring = np.column_stack([np.asarray(x).ravel(),
                                    np.asarray(y).ravel()])
            bad = int(ring_area(ring) <= 0) \
                + int(abs(abs(ring_area(ring))
                          - abs(ring_area(P))) > 1e-9)
            record("new_poly2ccw", n, bad, f"area {ring_area(ring)}")
        except Exception as e:  # noqa: BLE001
            record("new_poly2cw", 2, 2, f"poly2cw ERR {e}")
            record("new_poly2ccw", 2, 2, f"poly2ccw ERR {e}")
    # reducem / interpm properties
    for trial in range(4):
        t = np.linspace(0, 4, 60)
        lat = np.sin(t) + 0.05 * rng.random(60)
        lon = t.copy()
        try:
            la, lo = call("reducem",
                          [lat.reshape(-1, 1), lon.reshape(-1, 1),
                           np.array([[0.05]])], nout=2)
            la = np.asarray(la, float).ravel()
            lo = np.asarray(lo, float).ravel()
            n = 4
            bad = 0
            bad += int(not (la[0] == lat[0] and lo[0] == lon[0]))
            bad += int(not (la[-1] == lat[-1] and lo[-1] == lon[-1]))
            bad += int(not (2 <= len(la) < len(lat)))
            # every dropped point within tol of the kept polyline
            kept = np.column_stack([lo, la])
            orig = np.column_stack([lon, lat])
            dmax = 0.0
            for q in orig:
                dmin = np.inf
                for i in range(len(kept) - 1):
                    a, b = kept[i], kept[i + 1]
                    ab = b - a
                    tt = np.clip((q - a) @ ab / (ab @ ab), 0, 1)
                    dmin = min(dmin,
                               np.linalg.norm(q - (a + tt * ab)))
                dmax = max(dmax, dmin)
            bad += int(dmax > 0.05 + 1e-9)
            record("new_reducem", n, bad,
                   f"kept {len(la)} dmax {dmax}")
        except Exception as e:  # noqa: BLE001
            record("new_reducem", 4, 4, f"reducem ERR {e}")
        try:
            la, lo = call("interpm",
                          [np.array([[0.0], [3.0]]),
                           np.array([[0.0], [4.0]]),
                           np.array([[1.0]])], nout=2)
            la = np.asarray(la, float).ravel()
            lo = np.asarray(lo, float).ravel()
            seg = np.hypot(np.diff(la), np.diff(lo))
            n = 4
            bad = int(np.any(seg > 1.0 + 1e-9)) \
                + int(not (la[0] == 0 and lo[0] == 0)) \
                + int(not (la[-1] == 3 and lo[-1] == 4)) \
                + int(len(la) < 6)
            record("new_interpm", n, bad, f"seg {seg}")
        except Exception as e:  # noqa: BLE001
            record("new_interpm", 4, 4, f"interpm ERR {e}")

    # triangulation-object forms of EXISTING names (documented
    # method dispatch; TR itself is a new name, so these fail
    # before ext_fuzz334 for a different reason but with the
    # same element count)
    check_src("tri_method_forms",
              "TR=triangulation([1 2 3;2 4 3],"
              "[0 0;1 0;0 1;1 1]); F=freeBoundary(TR);"
              "nb=neighbors(TR,1); [C,R]=circumcenter(TR);"
              "[ti,b]=pointLocation(TR,[0.25 0.25]);",
              {"F": [[1, 2], [2, 4], [4, 3], [3, 1]],
               "nb": [[2, np.nan, np.nan]], "C": [[0.5, 0.5], [0.5, 0.5]],
               "ti": [[1]]}, tol=1e-9)

    # -------------------------------------- invalid inputs
    for name, args in [
            ("delaunay", [np.array([[0.0, 0.0], [1.0, 0.0]])]),
            ("delaunay", [np.array([[0.0, np.nan], [1.0, 0.0],
                                    [0.0, 1.0]])]),
            ("convhull", [np.array([[0.0, 0.0], [1.0, 1.0]])]),
            ("voronoi", [np.array([[0.0], [1.0]]),
                         np.array([[0.0], [1.0]])]),
            ("inpolygon", [np.array([[0.0]]), np.array([[0.0]]),
                           np.array([[0.0], [1.0]]),
                           np.array([[0.0]])]),
            ("pdist", [np.ones((3, 2)), "nosuchmetric"]),
            ("squareform", [np.ones((1, 4))]),
            ("polyshape", [np.array([[0.0, 1.0]]),
                           np.array([[0.0]])])]:
        check_invalid("invalid", name, args)
    for name, args in [
            ("triangulation", [np.array([[1.0, 2.0, 9.0]]),
                               np.eye(3, 2)]),
            ("alphaShape", [np.array([[0.0, 0.0]])]),
            ("alphaShape", [np.eye(3, 2), np.array([[-1.0]])]),
            ("subtract", [np.ones((2, 2)), np.ones((2, 2))]),
            ("polybool", ["nosuchop", np.ones((1, 3)),
                          np.ones((1, 3)), np.ones((1, 3)),
                          np.ones((1, 3))]),
            ("polybuffer", [np.array([[0.0, 1.0]]), np.array([[0.0, 1.0]]),
                            np.array([[-1.0]])])]:
        check_invalid("new_invalid", name, args)

if __name__ == "__main__":
    tot_n = tot_b = 0
    new_n = new_b = 0
    for sec in sorted(stats):
        n, b = stats[sec]
        tot_n += n
        tot_b += b
        if sec.startswith("new_"):
            new_n += n
            new_b += b
        flag = "" if b == 0 else "  <--"
        print(f"{sec:28s} {n:7d} elements {b:7d} bad{flag}")
        for ex in examples[sec]:
            print(f"    {ex[:220]}")
    print(f"TOTAL {tot_n} elements {tot_b} bad "
          f"({len(stats)} sections)")
    print(f"NEW-NAME sections {new_n} elements {new_b} bad")
    print(f"builtins {len(mr.BUILTINS)}")
