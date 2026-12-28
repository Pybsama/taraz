#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 298 guard: interpolation family.

Witness: fuzz298_scratch.py -- seeds 298298/2718/42 vs SciPy
adapted to the documented MathWorks contract; 342 mismatches
/ 5,154 elements before ext_fuzz298, 15 / 5,154 after (the
one documented core name added there: interpft).  The remaining
catalogued defects D1-D2 in fuzz298-fa.md were closed in
step 301 (ext_compat301); the pins below are now plain
passing tests.
"""
import os
import sys
import unittest

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestInterpGreen298(unittest.TestCase):
    def test_interpft_new_name(self):
        # sin sampled at 4 points, trigonometric upsample to 8
        np.testing.assert_allclose(
            val("x=interpft([0 1 0 -1],8);").ravel(),
            np.sin(np.arange(8) * np.pi / 4), atol=1e-12)
        # identity and downsample to the mean-bearing DC pair
        np.testing.assert_allclose(
            val("x=interpft([1 2 3 4],4);"), [[1, 2, 3, 4]])
        np.testing.assert_allclose(
            val("x=interpft([1 2 3 4],2);"), [[1.5, 3.5]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=interpft([1;2;3;4],8);").shape, (8, 1))
        # dim argument on a matrix
        got = val("x=interpft([0 1 0 -1;1 1 1 1],8,2);")
        np.testing.assert_allclose(
            got[0], np.sin(np.arange(8) * np.pi / 4), atol=1e-12)
        np.testing.assert_allclose(got[1], np.ones(8), atol=1e-12)
        # complex stays complex, nodes preserved on upsample
        got = val("x=interpft([1+1i 2 3 4],8);").ravel()
        np.testing.assert_allclose(got[::2], [1 + 1j, 2, 3, 4],
                                   atol=1e-12)
        for bad in ("x=interpft([1 2 3],0);", "x=interpft([1 2 3],2.5);",
                    "x=interpft('a',4);", "x=interpft([1 2],4,3);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_exact_existing_families(self):
        # interp1 methods and extrapolation contract
        self.assertTrue(np.isnan(
            val("x=interp1([0 1 2],[0 1 4],3);")[0, 0]))
        np.testing.assert_allclose(
            val("x=interp1([0 1 2 3],[0 1 4 9],3.5,'spline');"),
            [[12.25]])
        np.testing.assert_allclose(
            val("x=interp1([0 2 4],[0 20 40],[1 3],'nearest');"),
            [[20, 40]])
        np.testing.assert_allclose(
            val("x=interp1([0 1 2],[0 10 20],[-1 3],'linear',-9);"),
            [[-9, -9]])
        # spline / pchip pp coefs vs SciPy
        xs, ys = [0., 1, 2, 4], [1., 0, 3, 2]
        np.testing.assert_allclose(
            val("pp=spline([0 1 2 4],[1 0 3 2]); x=pp.coefs;"),
            CubicSpline(xs, ys, bc_type="not-a-knot").c.T)
        np.testing.assert_allclose(
            val("pp=pchip([0 1 2 4],[1 0 3 2]); x=pp.coefs;"),
            PchipInterpolator(xs, ys).c.T)
        np.testing.assert_allclose(
            val("x=ppval(mkpp([0 1 2],[0 1 0;0 2 1]),[0.5 1.5 3]);"),
            [[0.5, 2, 5]])
        # griddata / gridded / scattered 2-D
        np.testing.assert_allclose(
            val("x=griddata([0 1 0 0],[0 0 1 0],[0 0 0 1],"
                "[1 2 3 4],0.1,0.1,0.1);"), [[1.6]])
        np.testing.assert_allclose(
            val("F=griddedInterpolant([0 1],[0 1],[1 2;3 4]);"
                "x=F(0.5,0.5);"), [[2.5]])
        np.testing.assert_allclose(
            val("F=scatteredInterpolant([0;1;0],[0;0;1],[1;2;3]);"
                "x=F(0.1,0.1);"), [[1.3]])
        with self.assertRaises(Exception):
            env("x=interp1([0 1 1],[0 1 2],0.5);")


class TestCoreDefects298(unittest.TestCase):
    # D1/D2 closed in step 301 (ext_compat301)
    def test_d1_gridded_non2d_forms(self):
        # documented 1-D, V-only and 3-D griddedInterpolant
        np.testing.assert_allclose(
            val("F=griddedInterpolant([0 1 2],[0 1 4]); x=F(0.5);"),
            [[0.5]])
        np.testing.assert_allclose(
            val("F=griddedInterpolant([1 2;3 4]); x=F(1.5,1.5);"),
            [[2.5]])
        np.testing.assert_allclose(
            val("F=griddedInterpolant({[0 1],[0 1],[0 1]},"
                "cat(3,[1 2;3 4],[5 6;7 8])); x=F(0.5,0.5,0.5);"),
            [[4.5]])

    def test_d2_scattered_3d(self):
        # documented scatteredInterpolant(x, y, z, v)
        np.testing.assert_allclose(
            val("F=scatteredInterpolant([0;1;0;0],[0;0;1;0],"
                "[0;0;0;1],[1;2;3;4]); x=F(0.1,0.1,0.1);"),
            [[1.6]])


if __name__ == "__main__":
    unittest.main()
