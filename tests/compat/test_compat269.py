#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 269 guard (Lane 1): geometry defects D1/D2 + D12.

Witnesses: MathWorks documented contracts -- polyshape (empty
form, cell boundaries, NaN-separated boundaries with nesting
deciding solid/hole under 'auto', 'Simplify' true splitting a
self-intersecting boundary into regions and false leaving the
vertices with cancelling signed area, 'KeepCollinearPoints'
default false, NumRegions/NumHoles properties, the documented
bowtie example P=[0 0;1 1;1 0;0 1;0 0] -> simplified area 0.5,
2 regions, 7 vertices; unsimplified area 0, 1 region, 4
vertices) and pdist2 ('Smallest'/'Largest' K per column of Y,
ascending/descending, K>MX returns MX rows, [D,I] indices).
Closed-form areas/perimeters/centroids below are shoelace
arithmetic, not read off the implementation.  Before
ext_compat269: D1 gave area 17 / 2 regions, D2 forms errored,
pdist2 'Smallest' errored (ext_fuzz266 catalogue).
"""
import math
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


HOLE = ("polyshape([0 4 4 0 nan 1 2 2 1],"
        "[0 0 4 4 nan 1 1 2 2])")
HOLE_CW = ("polyshape([0 4 4 0 nan 1 1 2 2],"
           "[0 0 4 4 nan 1 2 2 1])")


class TestD1NanHole(unittest.TestCase):
    def test_hole_ccw(self):
        # 4x4 square minus 1x1 hole: area 15, perimeter 16+4,
        # centroid (16*2 - 1*1.5)/15 on both axes
        np.testing.assert_allclose(
            val(f"p={HOLE};x=[area(p) p.NumRegions p.NumHoles "
                "perimeter(p) centroid(p)];"),
            [[15, 1, 1, 20, 30.5 / 15, 30.5 / 15]])

    def test_hole_cw_same(self):
        np.testing.assert_allclose(
            val(f"p={HOLE_CW};x=[area(p) p.NumRegions p.NumHoles];"),
            [[15, 1, 1]])

    def test_hole_queries(self):
        env = mr.run_source(
            f"p={HOLE};h=ishole(p);"
            "x=[numboundaries(p) numsides(p) area(holes(p)) "
            "area(rmholes(p)) area(regions(p)) numregions(p)];"
        ).env
        self.assertEqual(list(np.asarray(env["h"]).ravel()),
                         [False, True])
        np.testing.assert_allclose(
            np.asarray(env["x"], dtype=float), [[2, 8, 1, 16, 15, 1]])
        env = mr.run_source(
            f"p={HOLE};x=isinterior(p,[1.5 3 5],[1.5 3 5]);").env
        self.assertEqual(list(np.asarray(env["x"]).ravel()),
                         [False, True, False])

    def test_island_triple_nest(self):
        # 6x6 solid, 4x4 hole, 2x2 island: 36-16+4=24
        np.testing.assert_allclose(
            val("p=polyshape([0 6 6 0 nan 1 5 5 1 nan 2 4 4 2],"
                "[0 0 6 6 nan 1 1 5 5 nan 2 2 4 4]);"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[24, 2, 1]])

    def test_disjoint_still_two_regions(self):
        np.testing.assert_allclose(
            val("p=polyshape([0 4 4 0 nan 11 12 12 11],"
                "[0 0 4 4 nan 11 11 12 12]);"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[17, 2, 0]])

    def test_polyarea_hole(self):
        np.testing.assert_allclose(
            val("x=polyarea([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2]);"), [[15]])
        np.testing.assert_allclose(
            val("x=polyarea([0 4 4 0 nan 1 1 2 2],"
                "[0 0 4 4 nan 1 2 2 1]);"), [[15]])
        np.testing.assert_allclose(
            val("x=polyarea([0 6 6 0 nan 1 5 5 1 nan 2 4 4 2],"
                "[0 0 6 6 nan 1 1 5 5 nan 2 2 4 4]);"), [[24]])
        # matrix-column form (step 266) unchanged
        np.testing.assert_allclose(
            val("x=polyarea([0 0;1 2;1 2;0 0],[0 0;0 0;1 1;1 1]);"),
            [[1, 2]])


class TestD2PolyshapeForms(unittest.TestCase):
    def test_empty(self):
        np.testing.assert_allclose(
            val("p=polyshape();x=[area(p) p.NumRegions p.NumHoles "
                "perimeter(p) size(p.Vertices)];"),
            [[0, 0, 0, 0, 0, 2]])

    def test_cell_boundaries(self):
        # two triangles of area 1 each (fuzz266 cell form)
        np.testing.assert_allclose(
            val("p=polyshape({[0 1 2],[2 3 4]},{[0 1 0],[1 2 1]});"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[2, 2, 0]])
        # cell form with a nested hole
        np.testing.assert_allclose(
            val("p=polyshape({[0 4 4 0],[1 2 2 1]},"
                "{[0 0 4 4],[1 1 2 2]});"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[15, 1, 1]])

    def test_keep_collinear_points(self):
        src = "polyshape([0 1 2 2 0],[0 0 0 1 1]%s)"
        np.testing.assert_allclose(
            val("p=" + src % "" + ";x=[area(p) numsides(p)];"),
            [[2, 4]])  # default false: collinear point removed
        np.testing.assert_allclose(
            val("p=" + src % ",'KeepCollinearPoints',true"
                + ";x=[area(p) numsides(p)];"),
            [[2, 5]])
        np.testing.assert_allclose(
            val("p=" + src % ",'KeepCollinearPoints',false"
                + ";x=[area(p) numsides(p)];"),
            [[2, 4]])

    def test_bowtie_simplified(self):
        # two unit triangles meeting at (1,1)
        np.testing.assert_allclose(
            val("p=polyshape([0 2 0 2],[0 0 2 2]);"
                "x=[area(p) p.NumRegions p.NumHoles perimeter(p)];"),
            [[2, 2, 0, 4 + 4 * math.sqrt(2)]])

    def test_documented_bowtie_example(self):
        # MathWorks polyshape example: P=[0 0;1 1;1 0;0 1;0 0]
        np.testing.assert_allclose(
            val("p=polyshape([0 0;1 1;1 0;0 1;0 0]);"
                "x=[area(p) p.NumRegions p.NumHoles "
                "size(p.Vertices,1)];"),
            [[0.5, 2, 0, 7]])
        np.testing.assert_allclose(
            val("p=polyshape([0 0;1 1;1 0;0 1;0 0],"
                "'Simplify',false);"
                "x=[area(p) p.NumRegions p.NumHoles "
                "size(p.Vertices,1)];"),
            [[0, 1, 0, 4]])

    def test_simplify_false_hole_kept(self):
        np.testing.assert_allclose(
            val(f"p=polyshape([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2],'Simplify',false);"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[15, 1, 1]])

    def test_solid_boundary_orientation(self):
        # 'ccw': CCW solid, CW hole -- here both loops CCW, so
        # no hole is subtracted (union of the two solids = 16)
        np.testing.assert_allclose(
            val("p=polyshape([0 4 4 0 nan 1 2 2 1],"
                "[0 0 4 4 nan 1 1 2 2],"
                "'SolidBoundaryOrientation','ccw');"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[16, 1, 0]])
        # 'cw' with a CW outer and CCW inner: hole subtracted
        np.testing.assert_allclose(
            val("p=polyshape([0 0 4 4 nan 1 2 2 1],"
                "[0 4 4 0 nan 1 1 2 2],"
                "'SolidBoundaryOrientation','cw');"
                "x=[area(p) p.NumRegions p.NumHoles];"),
            [[15, 1, 1]])

    def test_unknown_option_named_error(self):
        with self.assertRaises(Exception) as cm:
            val("x=area(polyshape([0 1 1 0],[0 0 1 1],"
                "'NoSuchOption',true));")
        self.assertIn("NoSuchOption", str(cm.exception))

    def test_numholes_on_derived_shapes(self):
        np.testing.assert_allclose(
            val("p=polyunion(polyshape([0 4 4 0],[0 0 4 4]),"
                "polyshape([1 2 2 1],[1 1 2 2]));"
                "x=[area(p) p.NumHoles];"), [[16, 0]])
        np.testing.assert_allclose(
            val("p=addboundary(polyshape([0 4 4 0],[0 0 4 4]),"
                "[1 2 2 1],[1 1 2 2]);x=[area(p) p.NumHoles];"),
            [[15, 1]])
        np.testing.assert_allclose(
            val("p=nsidedpoly(4,'SideLength',2);"
                "x=[area(p) p.NumHoles];"), [[4, 0]])


class TestD12Pdist2SmallestLargest(unittest.TestCase):
    X = "[0 0;3 4;6 0;3 0]"
    Y = "[0 0;6 0]"

    def test_smallest(self):
        # distances to (0,0): 0,5,6,3 ; to (6,0): 6,5,0,3
        np.testing.assert_allclose(
            val(f"[d,i]=pdist2({self.X},{self.Y},'euclidean',"
                "'Smallest',2);x=[d i];"),
            [[0, 0, 1, 3], [3, 3, 4, 4]])

    def test_largest(self):
        np.testing.assert_allclose(
            val(f"[d,i]=pdist2({self.X},{self.Y},'euclidean',"
                "'Largest',2);x=[d i];"),
            [[6, 6, 3, 1], [5, 5, 2, 2]])

    def test_no_metric_and_k_over_mx(self):
        # K=10 > MX=4 returns all 4 rows, ascending
        np.testing.assert_allclose(
            val(f"[d,i]=pdist2({self.X},[0 0],'Smallest',10);"
                "x=[d i];"),
            [[0, 1], [3, 4], [5, 2], [6, 3]])

    def test_dist_parameter_form(self):
        # minkowski p=1: cityblock distances to origin 0,7,6,3
        np.testing.assert_allclose(
            val(f"d=pdist2({self.X},[0 0],'minkowski',1,"
                "'Smallest',3);x=d;"),
            [[0], [3], [6]])

    def test_other_metric(self):
        # jaccard (step 266 contract): [1 2] vs [1 3] -> 1/2,
        # vs [1 2] -> 0
        np.testing.assert_allclose(
            val("[d,i]=pdist2([1 2;1 3],[1 2],'jaccard',"
                "'Smallest',1);x=[d i];"),
            [[0, 1]])

    def test_plain_pdist2_unchanged(self):
        np.testing.assert_allclose(
            val(f"x=pdist2({self.X},{self.Y});"),
            [[0, 6], [5, 5], [6, 0], [3, 3]])

    def test_two_outputs_require_name_value(self):
        with self.assertRaises(Exception):
            val(f"[d,i]=pdist2({self.X},{self.Y});x=d;")

    def test_bad_k_named_error(self):
        with self.assertRaises(Exception):
            val(f"d=pdist2({self.X},{self.Y},'Smallest',0);x=d;")


if __name__ == "__main__":
    unittest.main()
