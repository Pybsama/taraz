#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 266 guard: computational-geometry family.

Witness: fuzz266_scratch.py -- seeded differential fuzz
(seeds 266266/2718/42) vs scipy.spatial, closed-form polygon
measures, winding-number inpolygon and MathWorks contracts.
Before ext_fuzz266: 453/7,910 mismatches, all in classes
D1-D15 catalogued in ext_fuzz266.py.  After: 430/7,910, every
remaining mismatch a catalogued D1-D14 defect that an ext_fuzz
module cannot fix (existing names cannot be overridden) or a
D15 name still missing.  TestGeometryGreen pins exact behaviour
(including the 23 names D15 added); TestCoreDefects266 encodes
D6/D7/D14 as expectedFailure; D1/D2/D12 closed by ext_compat269 (step 269), D3/D4/D5/D8/D9/D10/D11/D13 by ext_compat266.
"""
import math
import unittest

import numpy as np
from scipy import spatial

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


class TestGeometryGreen(unittest.TestCase):
    def test_existing_family_exact(self):
        # delaunay simplex set vs scipy (order-insensitive)
        rng = np.random.default_rng(266)
        P = rng.normal(size=(20, 2))
        T = val("x=delaunay(P);".replace(
            "P", "[" + ";".join(f"{a} {b}" for a, b in P) + "]"))
        self.assertEqual(
            {tuple(sorted(r.astype(int))) for r in T},
            {tuple(sorted(s + 1)) for s in spatial.Delaunay(P).simplices})
        np.testing.assert_allclose(
            val("[k,a]=convhull([0 1 1 0 0.5],[0 0 1 1 0.5]);x=[k' a];"),
            [[1, 2, 3, 4, 1, 1]])
        np.testing.assert_allclose(
            val("x=polyarea([0 3 0],[0 0 4]);"), [[6]])
        np.testing.assert_allclose(
            val("x=pdist([0 0;3 4;3 0]);"), [[5, 3, 4]])
        np.testing.assert_allclose(
            val("x=squareform([5 3 4]);"),
            [[0, 5, 3], [5, 0, 4], [3, 4, 0]])
        np.testing.assert_allclose(
            val("x=rectint([0 0 3 3],[2 2 3 3]);"), [[1]])
        env = mr.run_source(
            "[i,o]=inpolygon([0.5;2;0],[0.5;2;0.5],"
            "[0 1 1 0],[0 0 1 1]);").env
        self.assertEqual(list(np.asarray(env["i"]).ravel()),
                         [True, False, True])
        self.assertEqual(list(np.asarray(env["o"]).ravel()),
                         [False, False, True])

    def test_boundary(self):
        # s=0 is the convex hull, closed loop, exact area
        np.testing.assert_allclose(
            val("[k,v]=boundary([0 1 1 0 0.5],[0 0 1 1 0.5],0);"
                "x=[k' v];"), [[1, 2, 3, 4, 1, 1]])
        # shrink factor: area non-increasing, loop closed
        rng = np.random.default_rng(7)
        P = rng.normal(size=(30, 2))
        src_p = "[" + ";".join(f"{a} {b}" for a, b in P) + "]"
        areas = []
        for s in (0, 0.5, 1):
            env = mr.run_source(
                f"[k,v]=boundary({src_p},{s});").env
            k = np.asarray(env["k"]).ravel()
            self.assertEqual(k[0], k[-1])
            areas.append(float(np.asarray(env["v"])[0, 0]))
        self.assertGreaterEqual(areas[0], areas[1])
        self.assertGreaterEqual(areas[1], areas[2])
        self.assertAlmostEqual(areas[0],
                               spatial.ConvexHull(P).volume, places=9)
        # 3-D volume at s=0
        np.testing.assert_allclose(
            val("[k,v]=boundary([0 0 0;1 0 0;0 1 0;0 0 1],0);x=v;"),
            [[1 / 6]])

    def test_polyshape_queries_and_transforms(self):
        np.testing.assert_allclose(
            val("x=boundingbox(polyshape([0 2 2 0],[0 0 1 1]));"),
            [[0, 0], [2, 1]])
        env = mr.run_source(
            "[i,o]=isinterior(polyshape([0 1 1 0],[0 0 1 1]),"
            "[0.5 2 0],[0.5 2 0.5]);").env
        self.assertEqual(list(np.asarray(env["i"]).ravel()),
                         [True, False, True])
        self.assertEqual(list(np.asarray(env["o"]).ravel()),
                         [False, False, True])
        # addboundary inside -> hole: area 16-1, counts exact
        np.testing.assert_allclose(
            val("p=addboundary(polyshape([0 4 4 0],[0 0 4 4]),"
                "[1 2 2 1],[1 1 2 2]);"
                "x=[area(p) numregions(p) numboundaries(p) "
                "numsides(p)];"), [[15, 1, 2, 8]])
        np.testing.assert_allclose(
            val("p=addboundary(polyshape([0 4 4 0],[0 0 4 4]),"
                "[1 2 2 1],[1 1 2 2]);x=area(holes(p));"), [[1]])
        np.testing.assert_allclose(
            val("p=addboundary(polyshape([0 4 4 0],[0 0 4 4]),"
                "[1 2 2 1],[1 1 2 2]);x=area(rmholes(p));"), [[16]])
        env = mr.run_source(
            "p=addboundary(polyshape([0 4 4 0],[0 0 4 4]),"
            "[1 2 2 1],[1 1 2 2]);x=ishole(p);").env
        self.assertEqual(list(np.asarray(env["x"]).ravel()),
                         [False, True])
        np.testing.assert_allclose(
            val("p=polyshape([0 1 1 0 nan 3 4 4 3],"
                "[0 0 1 1 nan 0 0 1 1]);x=area(regions(p))';"),
            [[1, 1]])
        np.testing.assert_allclose(
            val("p=polyshape([0 1 1 0 nan 3 4 4 3],"
                "[0 0 1 1 nan 0 0 1 1]);x=area(rmboundary(p,2));"),
            [[1]])
        # transforms: area/perimeter/centroid invariants
        np.testing.assert_allclose(
            val("q=rotate(polyshape([0 2 2 0],[0 0 1 1]),90);"
                "x=[area(q) perimeter(q)];"), [[2, 6]])
        np.testing.assert_allclose(
            val("q=rotate(polyshape([0 2 2 0],[0 0 1 1]),90);"
                "x=boundingbox(q);"), [[0.5, -0.5], [1.5, 1.5]])
        np.testing.assert_allclose(
            val("x=area(scale(polyshape([0 1 1 0],[0 0 1 1]),2));"),
            [[4]])
        np.testing.assert_allclose(
            val("q=translate(polyshape([0 1 1 0],[0 0 1 1]),[3 4]);"
                "x=centroid(q);"), [[3.5, 4.5]])
        np.testing.assert_allclose(
            val("[i,d]=nearestvertex(polyshape([0 1 1 0],"
                "[0 0 1 1]),2,0);x=[i d];"), [[2, 1]])
        env = mr.run_source(
            "x=issimplified(polyshape([0 1 1 0],[0 0 1 1]));").env
        self.assertTrue(bool(np.asarray(env["x"]).ravel()[0]))

    def test_nsidedpoly(self):
        # hexagon radius 2: area (3*sqrt3/2)*r^2, perimeter 6r
        np.testing.assert_allclose(
            val("p=nsidedpoly(6,'Radius',2);x=[area(p) perimeter(p)];"),
            [[6 * math.sqrt(3), 12]])
        np.testing.assert_allclose(
            val("x=area(nsidedpoly(4,'SideLength',2));"), [[4]])
        np.testing.assert_allclose(
            val("x=centroid(nsidedpoly(5,'Center',[1 2]));"),
            [[1, 2]], atol=1e-12)

    def test_triangulation_helpers(self):
        np.testing.assert_allclose(
            val("[c,r]=incenter([0 0;3 0;0 4],[1 2 3]);x=[c r];"),
            [[1, 1, 1]])
        F = val("x=freeBoundary([0 0;1 0;0 1;1 1],"
                "delaunay([0 0;1 0;0 1;1 1]));")
        self.assertEqual({tuple(sorted(r.astype(int))) for r in F},
                         {(1, 2), (2, 4), (3, 4), (1, 3)})
        T = val("x=delaunayn([0 0 0;1 0 0;0 1 0;0 0 1;1 1 1]);")
        self.assertEqual(T.shape[1], 4)
        self.assertTrue(np.all((T >= 1) & (T <= 5)))
        env = mr.run_source(
            "[k,b]=tsearchn([0 0;1 0;0 1],[1 2 3],[0.1 0.1;2 2]);"
            ).env
        k = np.asarray(env["k"], dtype=float).ravel()
        b = np.asarray(env["b"], dtype=float)
        self.assertEqual(k[0], 1)
        np.testing.assert_allclose(b[0], [0.8, 0.1, 0.1])
        self.assertTrue(np.isnan(k[1]) and np.isnan(b[1]).all())
        np.testing.assert_allclose(
            val("[k,d]=dsearchn([0 0;3 4],[0 0;3 3]);x=[k d];"),
            [[1, 0], [2, 1]])


class TestCoreDefects266(unittest.TestCase):
    """D1-D14: documented behaviour an ext_fuzz module cannot fix."""

    def test_d1_nan_hole(self):
        np.testing.assert_allclose(
            val("p=polyshape([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2]);x=[area(p) p.NumRegions];"),
            [[15, 1]])

    def test_d2_polyshape_forms(self):
        np.testing.assert_allclose(
            val("x=area(polyshape([0 2 0 2],[0 0 2 2]));"), [[2]])

    def test_d3_polyarea_matrix(self):
        np.testing.assert_allclose(
            val("x=polyarea([0 0;1 2;1 2;0 0],[0 0;0 0;1 1;1 1]);"),
            [[1, 2]])

    def test_d4_centroid_two_output(self):
        np.testing.assert_allclose(
            val("[a,b]=centroid(polyshape([0 2 2 0],[0 0 1 1]));"
                "x=[a b];"), [[1, 0.5]])

    def test_d5_inpolygon_shape(self):
        env = mr.run_source(
            "[i,o]=inpolygon([0.5 2 0],[0.5 2 0.5],"
            "[0 1 1 0],[0 0 1 1]);").env
        self.assertEqual(np.asarray(env["i"]).shape, (1, 3))

    @unittest.expectedFailure
    def test_d6_duplicate_points(self):
        T = val("x=delaunay([0 1 0 1 0],[0 0 1 1 0]);")
        self.assertEqual(T.shape, (2, 3))

    def test_d7_convhull_simplify(self):
        k = val("x=convhull([0 1 2 2 0;0 0 0 1 1]',"
                "'Simplify',false);")
        self.assertEqual(set(k.ravel().astype(int)), {1, 2, 3, 4, 5})

    def test_d8_pdist_jaccard(self):
        np.testing.assert_allclose(
            val("x=pdist([1 2;1 3],'jaccard');"), [[0.5]])

    def test_d9_pdist_cosine_zero(self):
        x = val("x=pdist([0 0;0 0],'cosine');")
        self.assertTrue(np.isnan(x).all())

    def test_d10_pdist_seuclidean(self):
        x = val("x=pdist([0 0;1 1;2 1],'seuclidean');")
        self.assertEqual(x.shape, (1, 3))

    def test_d11_squareform_asymmetric(self):
        with self.assertRaises(Exception):
            val("x=squareform([0 1 99;2 0 3;99 3 0]);")

    def test_d12_pdist2_smallest(self):
        np.testing.assert_allclose(
            val("[d,i]=pdist2([0 0;3 4],[0 0],'euclidean',"
                "'Smallest',1);x=[d i];"), [[0, 1]])

    def test_d13_rectint_empty(self):
        x = val("x=rectint(zeros(0,4),[0 0 1 1]);")
        self.assertEqual(x.shape, (0, 1))

    @unittest.expectedFailure
    def test_d14_dt_constructor(self):
        x = val("dt=delaunayTriangulation([0 0;1 0;0 1],[1 2 3]);"
                "x=dt.ConnectivityList;")
        np.testing.assert_allclose(x, [[1, 2, 3]])


if __name__ == "__main__":
    unittest.main()
