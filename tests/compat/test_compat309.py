#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 309 guard: integral defects D1-D5 from fuzz306-fa.md,
closed in ext_compat309.py.  References are analytic:
integral2 1/sqrt(x+y) = (4/3)(2^1.5-2), 1/sqrt(x^2+y^2) =
2*asinh(1) (1.762747174039086), contour 1/z from 1 via i to
-1 is i*pi, quad2d x*y over unit square is 0.25.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestD1Integral2Corner(unittest.TestCase):
    def test_singular_corners(self):
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) 1./sqrt(x+y),0,1,0,1);"),
            [[(4 / 3) * (2 ** 1.5 - 2)]], atol=1e-8)
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) 1./sqrt(x.^2+y.^2),"
                "0,1,0,1);"),
            [[2 * np.arcsinh(1.0)]], atol=1e-8)

    def test_regular_unchanged(self):
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) x.*y,0,1,0,@(x) x);"),
            [[0.125]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) exp(x+y),0,1,0,1);"),
            [[(np.e - 1) ** 2]], atol=1e-9)


class TestD2ComplexWaypoints(unittest.TestCase):
    def test_contour(self):
        np.testing.assert_allclose(
            val("x=integral(@(x) 1./x,1,-1,'Waypoints',1i);"),
            [[1j * np.pi]], atol=1e-9)
        # straight complex bound: integral of z from 0 to 1+i
        np.testing.assert_allclose(
            val("x=integral(@(z) z,0,1+1i);"),
            [[(1 + 1j) ** 2 / 2]], atol=1e-9)
        # real waypoints still delegate
        np.testing.assert_allclose(
            val("x=integral(@(x) abs(x-0.5),0,1,"
                "'Waypoints',0.5);"),
            [[0.25]], atol=1e-9)


class TestD3Quad2dErr(unittest.TestCase):
    def test_second_output(self):
        got = val("[q,e]=quad2d(@(x,y) x.*y,0,1,0,1); x=[q e];")
        np.testing.assert_allclose(got[0, 0], 0.25, atol=1e-9)
        self.assertGreaterEqual(got[0, 1].real, 0)
        np.testing.assert_allclose(
            val("x=quad2d(@(x,y) exp(x+y),0,1,0,1);"),
            [[(np.e - 1) ** 2]], atol=1e-5)


class TestD4QuadLegacy(unittest.TestCase):
    def test_legacy_signature(self):
        np.testing.assert_allclose(
            val("x=quad(@(x) x.^2,0,1,[],0);"), [[1 / 3]],
            atol=1e-9)
        np.testing.assert_allclose(
            val("x=quad(@(x,p) p*x.^2,0,1,1e-10,0,3);"),
            [[1]], atol=1e-9)
        fc = val("[q,fc]=quad(@(x) sin(x),0,pi); x=fc;")
        self.assertGreaterEqual(fc.ravel()[0].real, 3)
        np.testing.assert_allclose(
            val("x=quad(@(x) sin(x),0,pi);"), [[2]], atol=1e-9)


class TestD5TrapzScalarX(unittest.TestCase):
    def test_scalar_x_rejected(self):
        for src in ("x=trapz(2,[1 2 3]);",
                    "x=cumtrapz(2,[1 2 3]);",
                    "x=trapz(2,[1 2 3],2);"):
            with self.assertRaises(Exception):
                env(src)

    def test_vector_x_unchanged(self):
        np.testing.assert_allclose(
            val("x=trapz([0 2 4],[1 2 3]);"), [[8]])
        np.testing.assert_allclose(
            val("x=cumtrapz([0 2 4],[1 2 3]);"), [[0, 3, 8]])
        np.testing.assert_allclose(val("x=trapz([1 2 3]);"), [[4]])


if __name__ == "__main__":
    unittest.main()
