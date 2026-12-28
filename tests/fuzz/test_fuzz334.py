#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 334 guard: computational geometry family.

Witness: fuzz334_scratch.py -- seeds 334334/2718/42 vs
scipy.spatial references and closed-form documented MathWorks
contracts; 7168 mismatches / 35674 elements before
ext_fuzz334, 1399 / 35674 after (the 25 missing documented
names added there, 5769 elements).  Remaining mismatches are
the catalogued core defects D1-D9 in fuzz334-fa.md, pinned
below as expectedFailure.
"""
import math
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


class TestGeometryGreen334(unittest.TestCase):
    # ---------------------------------------------------- new names
    def test_new_triangulation_attachments(self):
        e = env("TR=triangulation([1 2 3;2 4 3],"
                "[0 0;1 0;0 1;1 1]); x=TR.Points;"
                "c=TR.ConnectivityList; E=edges(TR);")
        np.testing.assert_array_equal(e['x'],
                                      [[0, 0], [1, 0],
                                       [0, 1], [1, 1]])
        np.testing.assert_array_equal(e['c'], [[1, 2, 3],
                                               [2, 4, 3]])
        self.assertEqual(np.asarray(e['E']).shape, (5, 2))
        e = env("TR=triangulation([1 2 3;2 4 3],"
                "[0 0;1 0;0 1;1 1]);"
                "ea=edgeAttachments(TR,[2 3]);"
                "va=vertexAttachments(TR,2);")
        ea = np.asarray(e['ea'].data[0][0], float).ravel()
        va = np.asarray(e['va'].data[0][0], float).ravel()
        np.testing.assert_array_equal(ea, [1, 2])
        np.testing.assert_array_equal(va, [1, 2])
        with self.assertRaises(mr.EvalError):
            env("TR=triangulation([1 2 9],[0 0;1 0;0 1]);")

    def test_new_barycentric_nearest(self):
        e = env("TR=triangulation([1 2 3],[0 0;2 0;0 2]);"
                "C=barycentricToCartesian(TR,1,[0.5 0.25 0.25]);"
                "B=cartesianToBarycentric(TR,1,[0.5 0.5]);"
                "[ID,D]=nearestNeighbor(TR,[0.1 0.1;1.9 0.1]);")
        np.testing.assert_allclose(e['C'], [[0.5, 0.5]], atol=1e-12)
        np.testing.assert_allclose(e['B'],
                                   [[0.5, 0.25, 0.25]], atol=1e-12)
        np.testing.assert_array_equal(e['ID'], [[1], [2]])
        np.testing.assert_allclose(
            e['D'], [[math.sqrt(0.02)], [math.sqrt(0.02)]],
            atol=1e-12)

    def test_new_alpha_shape(self):
        e = env("shp=alphaShape([0 0;1 0;0 1;1 1;0.5 0.5],inf);"
                "a=shp.Alpha; F=boundaryFacets(shp);"
                "[k,av]=convexHull(shp);"
                "tf=isInterior(shp,[0.5 0.5;2 2]);"
                "spec=alphaSpectrum(shp);"
                "ca=criticalAlpha(shp,'one-region');")
        self.assertTrue(np.isinf(float(np.asarray(e['a']).ravel()[0])))
        self.assertEqual(np.asarray(e['F']).shape, (4, 2))
        self.assertAlmostEqual(float(np.asarray(e['av']).ravel()[0]),
                               1.0, places=12)
        np.testing.assert_array_equal(
            np.asarray(e['tf']).ravel(), [True, False])
        spec = np.asarray(e['spec'], float).ravel()
        self.assertTrue(np.all(np.diff(spec) >= 0))
        self.assertGreater(float(np.asarray(e['ca']).ravel()[0]), 0)
        with self.assertRaises(mr.EvalError):
            env("shp=alphaShape([0 0;1 0;0 1],-1);")

    def test_new_face_vertex_normal_feature(self):
        e = env("TR=triangulation([1 2 3;1 3 4],"
                "[0 0 0;1 0 0;0 1 0;0 0 1]);"
                "N=faceNormal(TR); V=vertexNormal(TR,1);"
                "E=featureEdges(TR,60);")
        np.testing.assert_allclose(e['N'], [[0, 0, 1], [1, 0, 0]],
                                   atol=1e-12)
        self.assertAlmostEqual(
            float(np.linalg.norm(np.asarray(e['V'], float))), 1.0,
            places=12)
        edges = set(tuple(row) for row in
                    np.asarray(e['E'], float).tolist())
        self.assertIn((1.0, 3.0), edges)

    def test_new_subtract_overlaps_polybool(self):
        e = env("a=polyshape([0 2 2 0],[0 0 2 2]);"
                "b=polyshape([1 3 3 1],[1 1 3 3]);"
                "c=subtract(a,b); x=area(c); t=overlaps(a,b);")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               3.0, places=12)
        self.assertTrue(bool(np.asarray(e['t']).ravel()[0]))
        # hole result
        e = env("a=polyshape([0 4 4 0],[0 0 4 4]);"
                "b=polyshape([1 2 2 1],[1 1 2 2]);"
                "c=subtract(a,b); x=area(c); nh=c.NumHoles;")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               15.0, places=12)
        self.assertEqual(float(np.asarray(e['nh']).ravel()[0]), 1)
        for op, ref in [("intersection", 1.0), ("union", 7.0),
                        ("subtraction", 3.0), ("xor", 6.0)]:
            e = env(f"[x,y]=polybool('{op}',[0 2 2 0],[0 0 2 2],"
                    "[1 3 3 1],[1 1 3 3]); pg=polyshape(x,y);"
                    "a=area(pg);")
            self.assertAlmostEqual(
                float(np.asarray(e['a']).ravel()[0]), ref, places=9)
        with self.assertRaises(mr.EvalError):
            env("c=subtract([0 0;1 1],[0 0;1 1]);")

    def test_new_polybuffer_orientation(self):
        e = env("pg=polybuffer(polyshape([0 1 1 0],[0 0 1 1]),"
                "0.5); x=area(pg);")
        self.assertAlmostEqual(
            float(np.asarray(e['x']).ravel()[0]),
            1 + 4 * 0.5 + math.pi * 0.25, delta=2e-3)
        e = env("[xb,yb]=polybuffer([0 1 1 0],[0 0 1 1],0.5);"
                "pg=polyshape(xb,yb); x=area(pg);")
        self.assertAlmostEqual(
            float(np.asarray(e['x']).ravel()[0]),
            1 + 4 * 0.5 + math.pi * 0.25, delta=2e-3)
        e = env("t=ispolycw([0 0 1 1],[0 1 1 0]);"
                "[x,y]=poly2ccw([0 0 1 1],[0 1 1 0]);"
                "a=polyarea(x,y);")
        self.assertTrue(bool(np.asarray(e['t']).ravel()[0]))
        self.assertAlmostEqual(float(np.asarray(e['a']).ravel()[0]),
                               1.0, places=12)

    def test_new_reducem_interpm(self):
        e = env("[la,lo]=reducem([0;0.51;1],[0;0.5;1],0.05);"
                "n=numel(la);")
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]), 2)
        e = env("[la,lo]=interpm([0;3],[0;4],1); n=numel(la);")
        self.assertGreaterEqual(
            float(np.asarray(e['n']).ravel()[0]), 6)
        seg = np.hypot(np.diff(np.asarray(e['la'], float).ravel()),
                       np.diff(np.asarray(e['lo'], float).ravel()))
        self.assertTrue(np.all(seg <= 1 + 1e-9))

    # ------------------------------------------------- clean families
    def test_clean_delaunay_hull_voronoin(self):
        e = env("P=[0 0;1 0;0 1;1 1;0.5 0.5]; T=delaunay(P);"
                "[k,av]=convhull(P); [V,C]=voronoin(P);")
        self.assertEqual(np.asarray(e['T']).shape, (4, 3))
        self.assertAlmostEqual(float(np.asarray(e['av']).ravel()[0]),
                               1.0, places=12)
        self.assertTrue(np.all(np.isinf(
            np.asarray(e['V'], float)[0])))

    def test_clean_polyshape_inpolygon_pdist(self):
        e = env("pg=polyshape([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2]); a=area(pg);"
                "[inn,onn]=inpolygon([0.5 1.5],[0.5 1.5],"
                "[0 4 4 0],[0 0 4 4]);"
                "d=pdist([0 0;3 4;3 0]); Z=squareform(d);")
        self.assertAlmostEqual(float(np.asarray(e['a']).ravel()[0]),
                               15.0, places=12)
        np.testing.assert_array_equal(e['d'], [[5, 3, 4]])
        np.testing.assert_array_equal(
            e['Z'], [[0, 5, 3], [5, 0, 4], [3, 4, 0]])


class TestGeometryDefects334(unittest.TestCase):
    """D1-D9 in fuzz334-fa.md; each asserts documented behaviour."""

    def test_d1_dt_object(self):
        e = env("DT=delaunayTriangulation([0 0;1 0;0 1;1 1]);"
                "x=DT.Points; c=DT.ConnectivityList;")
        np.testing.assert_array_equal(e['x'],
                                      [[0, 0], [1, 0],
                                       [0, 1], [1, 1]])
        e = env("DT=delaunayTriangulation([0 0;1 0;0 1;1 1],"
                "[1 2;2 4]); x=DT.Points;")
        np.testing.assert_array_equal(e['x'],
                                      [[0, 0], [1, 0],
                                       [0, 1], [1, 1]])

    def test_d2_voronoi_infinite(self):
        e = env("[vx,vy]=voronoi([0 1 0 1],[0 0 1 1]);"
                "n=size(vx,2);")
        # 4 ridges, each unbounded with one Inf endpoint
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]), 4)
        self.assertTrue(np.any(np.isinf(np.asarray(e['vx'],
                                                   float))))

    def test_d3_polyshape_bool_methods(self):
        e = env("a=polyshape([0 2 2 0],[0 0 2 2]);"
                "b=polyshape([1 3 3 1],[1 1 3 3]);"
                "c=intersect(a,b); x=area(c);"
                "d=union(a,b); y=area(d);"
                "f=xor(a,b); z=area(f);"
                "g=buffer(a,0.5); w=area(g);")
        self.assertAlmostEqual(float(np.asarray(e['x']).ravel()[0]),
                               1.0, places=9)
        self.assertAlmostEqual(float(np.asarray(e['y']).ravel()[0]),
                               7.0, places=9)
        self.assertAlmostEqual(float(np.asarray(e['z']).ravel()[0]),
                               6.0, places=9)

    def test_d4_tri_method_forms(self):
        e = env("TR=triangulation([1 2 3;2 4 3],"
                "[0 0;1 0;0 1;1 1]); F=freeBoundary(TR);"
                "nb=neighbors(TR,1); [C,R]=circumcenter(TR);"
                "[ti,b]=pointLocation(TR,[0.25 0.25]);")
        self.assertEqual(np.asarray(e['F']).shape, (4, 2))
        self.assertEqual(float(np.asarray(e['ti']).ravel()[0]), 1)

    def test_d5_point_location_nan(self):
        e = env("[ti,b]=pointLocation([0 0;2 0;0 2],[1 2 3],"
                "[3 3]);")
        self.assertTrue(np.isnan(float(np.asarray(e['ti'])
                                       .ravel()[0])))

    def test_d6_convhull_simplify(self):
        e = env("k=convhull([0 1 1 0 0.5],[0 0 1 1 0],"
                "'Simplify',true); n=numel(k);")
        self.assertEqual(float(np.asarray(e['n']).ravel()[0]), 5)

    def test_d7_isinterior_shape(self):
        e = env("pg=polyshape([0 1 1 0],[0 0 1 1]);"
                "[inn,onn]=isinterior(pg,[0.5 2],[0.5 0.5]);")
        self.assertEqual(np.asarray(e['inn']).shape, (1, 2))

    def test_d8_pdist_custom(self):
        x = val("x=pdist([0 0;3 4;6 0],"
                "@(a,b) abs(a(1)-b(1))+abs(a(2)-b(2)));")
        np.testing.assert_array_equal(x, [[7, 6, 7]])

    def test_d9_alpha_area_method(self):
        e = env("shp=alphaShape([0 0;1 0;0 1;1 1],inf);"
                "a=area(shp); p=perimeter(shp);")
        self.assertAlmostEqual(float(np.asarray(e['a']).ravel()[0]),
                               1.0, places=9)
        self.assertAlmostEqual(float(np.asarray(e['p']).ravel()[0]),
                               4.0, places=9)


if __name__ == '__main__':
    unittest.main()
