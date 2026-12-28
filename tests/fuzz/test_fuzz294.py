#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 294 guard: polynomial + special-function family.

Witness: fuzz294_scratch.py -- seeds 294294/2718/42 vs
NumPy/SciPy as independent reference adapted to the documented
MathWorks contract; 278 mismatches / 6,234 elements before
ext_fuzz294, 8 / 6,234 after (the two documented names added
there: polyvalm, convmtx).  The remaining catalogued defects
D1-D2 in fuzz294-fa.md were closed at step 297
(ext_compat297); their pins below are normal tests now.
"""
import os
import sys
import unittest

import numpy as np
from scipy import special as sp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestPolySpecialGreen294(unittest.TestCase):
    def test_new_documented_names(self):
        # polyvalm: X^2 - I for X = [1 2; 3 4]
        np.testing.assert_allclose(
            val("x=polyvalm([1 0 -1],[1 2;3 4]);"),
            [[6, 10], [15, 21]])
        np.testing.assert_allclose(
            val("x=polyvalm([5],[1 2;3 4]);"), 5 * np.eye(2))
        with self.assertRaises(Exception):
            env("x=polyvalm([1 1],[1 2 3;4 5 6]);")
        with self.assertRaises(Exception):
            env("x=polyvalm('a',eye(2));")

        C = np.asarray(env("x=convmtx([1 2],3);")["x"], float)
        np.testing.assert_allclose(
            C, [[1, 0, 0], [2, 1, 0], [0, 2, 1], [0, 0, 2]])
        np.testing.assert_allclose(
            C @ [1.0, 2, 3], np.convolve([1, 2], [1, 2, 3]))
        with self.assertRaises(Exception):
            env("x=convmtx([1 2],0);")
        with self.assertRaises(Exception):
            env("x=convmtx([1 2],2.5);")

    def test_exact_existing_families(self):
        np.testing.assert_allclose(val("x=polyval([1 0 -1],[0 1 2]);"),
                                   [[-1, 0, 3]])
        np.testing.assert_allclose(
            np.sort(val("x=roots([1 0 -1]);").ravel()), [-1, 1])
        self.assertEqual(val("x=size(roots([5]));").tolist(),
                         [[0, 1]])
        np.testing.assert_allclose(val("x=conv([1 2 3],[1 1],'same');"),
                                   [[3, 5, 3]])
        np.testing.assert_allclose(val("x=conv([1 2 3],[1 1],'valid');"),
                                   [[3, 5]])
        e = env("[q,r]=deconv([1 0 1],[1 1]);")
        np.testing.assert_allclose(np.asarray(e["q"], float), [[1, -1]])
        np.testing.assert_allclose(np.asarray(e["r"], float),
                                   [[0, 0, 2]])
        e = env("[r,p,k]=residue([1],[1 2 1]);")
        np.testing.assert_allclose(np.asarray(e["r"], float),
                                   [[0], [1]])
        np.testing.assert_allclose(
            val("x=polyfit([0 1 2],[1 3 7],2);"), [[1, 1, 1]],
            atol=1e-12)
        np.testing.assert_allclose(val("x=polyder([5]);"), [[0]])
        self.assertAlmostEqual(val("x=gamma(0.5);")[0, 0],
                               np.sqrt(np.pi))
        self.assertAlmostEqual(val("x=betainc(0.5,2,3);")[0, 0], 0.6875)
        self.assertAlmostEqual(val("x=gammainc(1,2,'upper');")[0, 0],
                               sp.gammaincc(2, 1))
        self.assertAlmostEqual(val("x=besselj(0,1);")[0, 0],
                               sp.jv(0, 1))
        self.assertAlmostEqual(val("x=airy(0,0);")[0, 0],
                               sp.airy(0)[0])
        np.testing.assert_allclose(
            val("x=legendre(2,0.5,'sch');").ravel(),
            [-0.125, 0.75, 0.649519052838329], atol=1e-12)
        e = env("[K,E]=ellipke(1);")
        self.assertTrue(np.isinf(np.asarray(e["K"], float)[0, 0]))
        self.assertEqual(np.asarray(e["E"], float)[0, 0], 1.0)
        self.assertAlmostEqual(val("x=psi(1);")[0, 0],
                               -np.euler_gamma)
        self.assertTrue(np.isnan(val("x=erfinv(2);")[0, 0]))


class TestCoreDefects294(unittest.TestCase):
    def test_d1_polyarea_self_intersecting(self):
        # MATLAB polyarea is the absolute shoelace sum; the
        # bowtie's two lobes cancel and the result is 0.
        got = val("x=polyarea([0 1 1 0],[0 1 0 1]);")
        self.assertEqual(got[0, 0], 0.0)

    def test_d2_legendre_empty_shape(self):
        self.assertEqual(val("x=size(legendre(2,[]));").tolist(),
                         [[3, 0]])


if __name__ == "__main__":
    unittest.main()
