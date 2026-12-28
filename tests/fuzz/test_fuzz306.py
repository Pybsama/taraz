#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 306 guard: numerical integration + ODE family.

Witness: fuzz306_scratch.py -- seeds 306306/2718/42 vs
analytic values and NumPy/SciPy adapted to the documented
MathWorks contract; 78 mismatches / 1,608 elements before
ext_fuzz306, 36 / 1,608 after (the three documented legacy
names added there: quadl, quadv, triplequad).  Remaining
mismatches are the catalogued core defects D1-D5 in
fuzz306-fa.md, pinned below; closed step 309 in ext_compat309.py, fuzz rerun 0/1608.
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


class TestIntegrationGreen306(unittest.TestCase):
    def test_new_legacy_names(self):
        np.testing.assert_allclose(
            val("x=quadl(@(x) x.^2,0,1);"), [[1 / 3]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=quadl(@(x) 1./sqrt(x),0,1);"), [[2]], atol=1e-8)
        np.testing.assert_allclose(
            val("x=quadl(@(x,p) p*x.^2,0,1,[],0,3);"), [[1]],
            atol=1e-9)
        q, fc = env("[q,fc]=quadl(@(x) sin(x),0,pi);")["q"], \
            env("[q,fc]=quadl(@(x) sin(x),0,pi);")["fc"]
        np.testing.assert_allclose(np.asarray(q, dtype=float),
                                   [[2]], atol=1e-9)
        self.assertGreaterEqual(float(np.asarray(fc).ravel()[0]), 3)
        np.testing.assert_allclose(
            val("x=quadv(@(x) [x; x.^2],0,1);"),
            [[0.5], [1 / 3]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=triplequad(@(x,y,z) x.*y.*z,0,1,0,1,0,1);"),
            [[0.125]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=triplequad(@(x,y,z) exp(x+y+z),"
                "0,1,0,1,0,1,1e-10,'quadl');"),
            [[(np.e - 1) ** 3]], atol=1e-8)
        for bad in ("x=quadl(@(x) x,0);",
                    "x=triplequad(@(x,y,z) x.*y.*z,0,1,0,1,0);",
                    "x=quadv(@(x) [x; x.^2],0);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_exact_existing_families(self):
        np.testing.assert_allclose(
            val("x=trapz([0 1 2],[0 1 4]);"), [[3]])
        np.testing.assert_allclose(
            val("x=cumtrapz([1 2;3 4],2);"), [[0, 1.5], [0, 3.5]])
        np.testing.assert_allclose(
            val("x=integral(@(x) 1./sqrt(x),0,1);"), [[2]],
            atol=1e-9)
        np.testing.assert_allclose(
            val("x=integral(@(x) exp(-x.^2),-inf,inf);"),
            [[np.sqrt(np.pi)]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) x.*y,0,1,0,@(x) x);"),
            [[0.125]], atol=1e-9)
        np.testing.assert_allclose(
            val("[q,e]=quadgk(@(x) sin(x),0,pi); x=q;"), [[2]],
            atol=1e-9)
        for solver in ("ode45", "ode23", "ode15s", "ode23s"):
            np.testing.assert_allclose(
                val(f"[t,y]={solver}(@(t,y) -y,[0 1],1,"
                    "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                    " x=y(end);"),
                [[np.exp(-1)]], atol=1e-8)
        np.testing.assert_allclose(
            val("sol=ode45(@(t,y)-y,[0 1],1,"
                "odeset('RelTol',1e-10,'AbsTol',1e-12));"
                " x=deval(sol,0.5);"),
            [[np.exp(-0.5)]], atol=1e-8)
        np.testing.assert_allclose(
            val("o=odeset(odeset('RelTol',1e-6),"
                "odeset('AbsTol',1e-9));"
                " x=[odeget(o,'RelTol') odeget(o,'AbsTol')];"),
            [[1e-6, 1e-9]])


class TestDefects306Closed309(unittest.TestCase):
    def test_d1_integral2_singular_corner(self):
        # integrable corner singularity, analytic (4/3)(2^1.5-2)
        np.testing.assert_allclose(
            val("x=integral2(@(x,y) 1./sqrt(x+y),0,1,0,1);"),
            [[(4 / 3) * (2 ** 1.5 - 2)]], atol=1e-7)

    def test_d2_integral_complex_waypoints(self):
        # contour 1 -> i -> -1 of 1/z is i*pi
        np.testing.assert_allclose(
            val("x=integral(@(x) 1./x,1,-1,'Waypoints',1i);"),
            [[1j * np.pi]], atol=1e-8)

    def test_d3_quad2d_err_output(self):
        # documented [q,errbnd] = quad2d(...)
        got = val("[q,e]=quad2d(@(x,y) x.*y,0,1,0,1); x=[q e];")
        np.testing.assert_allclose(got[0, 0], 0.25, atol=1e-9)
        self.assertGreaterEqual(got[0, 1].real, 0)

    def test_d4_quad_legacy_signature(self):
        # documented quad(fun,a,b,tol,trace,p1,...), tol=[] default,
        # [q,fcnt] second output
        np.testing.assert_allclose(
            val("x=quad(@(x) x.^2,0,1,[],0);"), [[1 / 3]],
            atol=1e-9)
        np.testing.assert_allclose(
            val("x=quad(@(x,p) p*x.^2,0,1,1e-10,0,3);"), [[1]],
            atol=1e-9)
        fc = val("[q,fc]=quad(@(x) sin(x),0,pi); x=fc;")
        self.assertGreaterEqual(fc.ravel()[0].real, 3)

    def test_d5_trapz_scalar_x(self):
        # X is a coordinate vector, not a spacing scalar
        with self.assertRaises(Exception):
            env("x=trapz(2,[1 2 3]);")
        with self.assertRaises(Exception):
            env("x=cumtrapz(2,[1 2 3]);")


if __name__ == "__main__":
    unittest.main()
