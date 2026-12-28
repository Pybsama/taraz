#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 230 guard: interpolation family.

Witness: fuzz_230.py, seeded differential fuzz against
SciPy plus the documented MathWorks contract -- 1,028
cases on each of seeds 230230/2718/42, mismatches
483/468/479 (1,430/3,084) before ext_fuzz230.py and
108/95/105 (308/3,084) after.  interp3, interpn, makima
and griddatan were undefined and are registered in
ext_fuzz230.py; every remaining mismatch is a defect in
mr.py that an ext module cannot override, classified in
ext_fuzz230.py.  Exact: interp2 linear/nearest/cubic,
spline/pchip functions, interp1 all methods, griddata
2-D, the error contract, and the four new names.

TestInterpGreen pins correct behaviour that already
holds.  TestCoreDefects230 encodes the correct MATLAB
behaviour per defect class (red until the coordinator
patches mr.py):
  1. interp2 spline/makima extrapolate by default.
  2. interp2 nearest tie to the larger coordinate.
  3. interp2 linear exact knot beside a NaN neighbour.
  4. griddata 3-D form.
  5. spline/pchip NaN y propagates (probable contract).
"""
import math
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return mr.run_source(src).env[var]


class TestInterpGreen(unittest.TestCase):
    def test_interp3_linear(self):
        # V(i,j,k) = x_j + 2*y_i + 3*z_k on unit grids
        src = ("V=zeros(2,3,2);"
               "for i=1:2, for j=1:3, for k=1:2,"
               "V(i,j,k)=(j-1)+2*(i-1)+3*(k-1); end, end, end;"
               "x=interp3([0 1 2],[0 1],[0 1],V,0.5,0.25,0.5);")
        self.assertAlmostEqual(val(src)[0, 0], 0.5 + 0.5 + 1.5)

    def test_interp3_spline_extrapolates(self):
        src = ("x=interp3([0 1 2 3],[0 1],[0 1],"
               "cat(3,[0 1 4 9;0 1 4 9],[0 1 4 9;0 1 4 9]),"
               "3.5,0.5,0.5,'spline');")
        self.assertAlmostEqual(val(src)[0, 0], 12.25, places=9)

    def test_interp3_refine_shape(self):
        src = "x=interp3(ones(2,3,2),1);"
        self.assertEqual(val(src).shape, (3, 5, 3))

    def test_interpn_pchip_nan_outside_spline_extrap(self):
        base = "interpn([0 1 2 3],[0 1 4 9],3.5,'%s')"
        self.assertTrue(math.isnan(val(
            f"x={base % 'pchip'};")[0, 0]))
        self.assertAlmostEqual(val(
            f"x={base % 'spline'};")[0, 0], 12.25, places=9)
        self.assertTrue(math.isnan(val(
            f"x={base % 'linear'};")[0, 0]))

    def test_interpn_extrapval(self):
        src = ("x=interpn([0 1],[0 1],[1 2;3 4],2,0.5,"
               "'linear',-9);")
        self.assertEqual(val(src)[0, 0], -9.0)

    def test_interpn_queryvec_expansion(self):
        src = ("x=interpn([0 1],[0 10],[0 10;1 11],"
               "[0 0.5 1],[0 5]);")
        got = val(src)
        self.assertEqual(got.shape, (3, 2))
        self.assertAlmostEqual(got[1, 1], 5.5)

    def test_makima_pp_and_value(self):
        # agrees with the interp1 'makima' method
        a = val("x=makima([0 1 2 4],[0 1 0 2],[0.5 3]);")
        b = val("x=interp1([0 1 2 4],[0 1 0 2],[0.5 3],"
                "'makima');")
        np.testing.assert_allclose(a, b, rtol=0, atol=1e-12)
        c = val("pp=makima([0 1 2],[0 1 0]);"
                "x=ppval(pp,[0 1 2]);")
        np.testing.assert_allclose(c, [[0.0, 1.0, 0.0]],
                                   atol=1e-12)

    def test_makima_nan_y(self):
        self.assertTrue(math.isnan(
            val("x=makima([0 1 2],[0 NaN 1],0.5);")[0, 0]))

    def test_griddatan_linear_nearest_natural(self):
        pts = "[0 0;1 0;0 1;1 1;0.5 0.5]"
        v = "[0;1;2;3;1.5]"  # v = x + 2y
        got = val(f"x=griddatan({pts},{v},[0.25 0.25;5 5]);")
        self.assertEqual(got.shape, (2, 1))
        self.assertAlmostEqual(got[0, 0], 0.75)
        self.assertTrue(math.isnan(got[1, 0]))
        got = val(f"x=griddatan({pts},{v},[0.25 0.25],"
                  f"'natural');")
        self.assertAlmostEqual(got[0, 0], 0.75, places=7)
        got = val(f"x=griddatan({pts},{v},[5 5],'nearest');")
        self.assertEqual(got[0, 0], 3.0)

    def test_new_name_errors(self):
        for src in ("x=interpn([0 2 1],[1 2 3],0.5);",
                    "x=makima([0 1 1],[1 2 3],0.5);",
                    "x=griddatan([0 0;1 0;0 1],[1 2 3],"
                    "[0.5 0.5],'cubic');",
                    "x=interp3([0 1],[0 1],[0 1],ones(2,2,2),"
                    "0.5,0.5,0.5,'pchip');"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_core_exact_pins(self):
        # interp2 cubic passes through the samples
        got = val("x=interp2([0 1 2],[0 1 2],"
                  "[1 2 3;4 5 6;7 8 9],1,1,'cubic');")
        self.assertAlmostEqual(got[0, 0], 5.0, places=9)
        # clamped spline honours end slopes (x^2, slopes 0/4)
        got = val("x=spline([0 1 2],[0 0 1 4 4],1.5);")
        self.assertAlmostEqual(got[0, 0], 2.25, places=9)
        # griddata linear
        got = val("x=griddata([0 1 0 1],[0 0 1 1],"
                  "[1 2 3 4],0.5,0.5);")
        self.assertAlmostEqual(got[0, 0], 2.5, places=9)


class TestCoreDefects230(unittest.TestCase):
    def test_interp2_spline_makima_extrapolate(self):
        base = ("interp2([0 1 2 3],[0 1 2],"
                "[0 1 4 9;0 1 4 9;0 1 4 9],3.5,1,'%s')")
        self.assertAlmostEqual(
            val(f"x={base % 'spline'};")[0, 0], 12.25,
            places=9)
        self.assertAlmostEqual(
            val(f"x={base % 'makima'};")[0, 0], 11.84375,
            places=9)

    def test_interp2_nearest_tie(self):
        got = val("x=interp2([0 1],[0 1],[1 2;3 4],"
                  "0.5,0.5,'nearest');")
        self.assertEqual(got[0, 0], 4.0)

    def test_interp2_nan_knot(self):
        got = val("x=interp2([0 1],[0 1],[1 NaN;3 4],0,0);")
        self.assertEqual(got[0, 0], 1.0)

    def test_griddata_3d(self):
        got = val("x=griddata([0 1 0 0],[0 0 1 0],"
                  "[0 0 0 1],[1 2 3 4],0.1,0.1,0.1);")
        self.assertAlmostEqual(got[0, 0], 1.6, places=9)

    def test_spline_pchip_nan_y(self):
        for name in ("spline", "pchip"):
            got = val(f"x={name}([0 1 2],[0 NaN 1],0.5);")
            self.assertTrue(math.isnan(got[0, 0]), name)


if __name__ == "__main__":
    unittest.main()
