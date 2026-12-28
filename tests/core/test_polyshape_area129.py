#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard (step 129): MATLAB polyshape area/perimeter/centroid.

polyshape stored Area/Perimeter/Centroid fields, but the MATLAB
functions area(p), perimeter(p), centroid(p) were undefined
(step-121 finding), so documented polyshape code died at the first
measurement call.  `area` is also MATLAB's area-plot function, so
dispatch is by argument type: a polyshape gives the numeric area,
numeric arguments keep plotting (no area plot existed in Taraz
before this step; numeric area delegates to the existing plot
renderer, which draws the curve without a filled region).

Witness: independent shoelace / edge-length / centroid-formula
recomputation in plain Python below (written from the textbook
formulas, not shared with ext_phase191_polyshape.py), over convex,
concave, holed, disjoint and CW/CCW-input polygons, agreeing to
1e-12; plus an area-plot regression check that numeric area(x, y)
and area(y) render exactly what plot(x, y) / plot(y) render.
"""
import math
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def val(src, name="x"):
    return np.asarray(env(src)[name], dtype=float)


# ------------------------------------------------- independent oracle
def oracle(loops):
    """loops: [(pts, sign)] outer sign +1, hole sign -1, pts in either
    winding.  Returns (area, perimeter, (cx, cy)) from the shoelace
    and centroid formulas applied loop by loop."""
    area = per = mx = my = 0.0
    for pts, sign in loops:
        n = len(pts)
        a2 = cx = cy = 0.0
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            cr = x1 * y2 - x2 * y1
            a2 += cr
            cx += (x1 + x2) * cr
            cy += (y1 + y2) * cr
            per += math.hypot(x2 - x1, y2 - y1)
        # normalise winding, then apply the loop's sign
        if a2 < 0:
            a2, cx, cy = -a2, -cx, -cy
        area += sign * a2 / 2.0
        mx += sign * cx
        my += sign * cy
    return area, per, (mx / (6.0 * area), my / (6.0 * area))


def mvec(pts):
    xs = " ".join(repr(p[0]) for p in pts)
    ys = " ".join(repr(p[1]) for p in pts)
    return f"[{xs}], [{ys}]"


class TestPolyshapeMeasures(unittest.TestCase):
    def check(self, build, loops):
        e = env(build + "a = area(P); p = perimeter(P); c = centroid(P);")
        ea, ep, (ecx, ecy) = oracle(loops)
        self.assertAlmostEqual(float(e["a"][0, 0]), ea, delta=1e-12)
        self.assertAlmostEqual(float(e["p"][0, 0]), ep, delta=1e-12)
        self.assertEqual(np.asarray(e["c"]).shape, (1, 2))
        self.assertAlmostEqual(float(e["c"][0, 0]), ecx, delta=1e-12)
        self.assertAlmostEqual(float(e["c"][0, 1]), ecy, delta=1e-12)
        return ea, ep, ecx, ecy

    def test_convex_ccw(self):
        pts = [(0, 0), (3, 0), (4, 2), (1, 3), (-1, 1)]
        self.check(f"P = polyshape({mvec(pts)});", [(pts, +1)])

    def test_convex_cw_input_same(self):
        pts = [(0, 0), (-1, 1), (1, 3), (4, 2), (3, 0)]  # CW order
        self.check(f"P = polyshape({mvec(pts)});", [(pts, +1)])

    def test_concave(self):
        pts = [(0, 0), (3, 0), (3, 1), (1, 1), (1, 3), (0, 3)]
        self.check(f"P = polyshape({mvec(pts)});", [(pts, +1)])

    def test_disjoint_regions(self):
        a = [(0, 0), (1, 0), (1, 1), (0, 1)]
        b = [(3, 2), (6, 2), (6, 4), (3, 4)]
        build = ("P = polyshape([0 1 1 0 nan 3 6 6 3],"
                 " [0 0 1 1 nan 2 2 4 4]);")
        self.check(build, [(a, +1), (b, +1)])

    def test_holed_frame(self):
        # ring of 4 bars: outer 4x4, hole 2x2 (as in phase191 tests)
        build = ("B1 = polyshape([0 4 4 0],[0 0 1 1]);"
                 "B2 = polyshape([0 4 4 0],[3 3 4 4]);"
                 "B3 = polyshape([0 1 1 0],[1 1 3 3]);"
                 "B4 = polyshape([3 4 4 3],[1 1 3 3]);"
                 "P = polyunion(polyunion(B1, B2), polyunion(B3, B4));")
        outer = [(0, 0), (4, 0), (4, 4), (0, 4)]
        hole = [(1, 1), (3, 1), (3, 3), (1, 3)]
        ea, ep, ecx, ecy = self.check(build, [(outer, +1), (hole, -1)])
        self.assertAlmostEqual(ea, 12.0, delta=1e-12)
        self.assertAlmostEqual(ep, 16.0 + 8.0, delta=1e-12)
        self.assertAlmostEqual(ecx, 2.0, delta=1e-12)
        self.assertAlmostEqual(ecy, 2.0, delta=1e-12)

    def test_consistent_with_stored_fields(self):
        e = env("P = polyshape([0 3 3 1 1 0], [0 0 1 1 3 3]);"
                "a = area(P); fa = P.Area;"
                "p = perimeter(P); fp = P.Perimeter;"
                "c = centroid(P); fc = P.Centroid;")
        self.assertEqual(float(e["a"][0, 0]), float(e["fa"][0, 0]))
        self.assertEqual(float(e["p"][0, 0]), float(e["fp"][0, 0]))
        np.testing.assert_array_equal(np.asarray(e["c"], dtype=float),
                                      np.asarray(e["fc"], dtype=float))

    def test_empty_polyshape(self):
        e = env("P = polyintersect(polyshape([0 1 1 0],[0 0 1 1]),"
                " polyshape([3 4 4 3],[0 0 1 1]));"
                "a = area(P); p = perimeter(P); c = centroid(P);")
        self.assertEqual(float(e["a"][0, 0]), 0.0)
        self.assertEqual(float(e["p"][0, 0]), 0.0)
        self.assertTrue(np.isnan(np.asarray(e["c"], dtype=float)).all())

    def test_array_of_polyshapes(self):
        e = env("P = polyshape([0 1 1 0],[0 0 1 1]);"
                "Q = polyshape([0 2 2 0],[0 0 2 2]);"
                "R = [P Q]; a = area(R); p = perimeter(R);"
                "c = centroid(R);")
        np.testing.assert_allclose(np.asarray(e["a"], dtype=float),
                                   [[1.0, 4.0]], rtol=0, atol=1e-12)
        np.testing.assert_allclose(np.asarray(e["p"], dtype=float),
                                   [[4.0, 8.0]], rtol=0, atol=1e-12)
        np.testing.assert_allclose(np.asarray(e["c"], dtype=float),
                                   [[0.5, 0.5], [1.0, 1.0]],
                                   rtol=0, atol=1e-12)

    def test_errors(self):
        for bad in ("x = perimeter([1 2 3]);",
                    "x = centroid([1 2 3]);",
                    "P = polyshape([0 1 1 0],[0 0 1 1]);"
                    " x = perimeter(P, P);",
                    "P = polyshape([0 1 1 0],[0 0 1 1]);"
                    " x = centroid(P, 1);"):
            with self.assertRaises(EvalError, msg=bad):
                run_source(bad)


class TestAreaPlotDispatch(unittest.TestCase):
    def test_numeric_area_plots_like_plot(self):
        for data in ("[1 3 2 4]", "[0 1 2 3], [1 3 2 4]"):
            got = run_source(f"area({data});").output
            want = run_source(f"plot({data});").output
            self.assertTrue(got, data)
            self.assertEqual(got, want, data)

    def test_polyshape_area_does_not_plot(self):
        r = run_source("P = polyshape([0 2 2 0],[0 0 1 1]);"
                       "a = area(P);")
        self.assertEqual(float(r.env["a"][0, 0]), 2.0)
        self.assertEqual(r.output, [])


if __name__ == "__main__":
    unittest.main()
