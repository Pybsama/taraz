#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 290 guard: linear-algebra family.

Witness: fuzz290_scratch.py -- seeds 290290/2718/42 vs NumPy
as independent reference (unique values direct; factorisations
by reconstruction/structure residuals); 1,077 mismatches /
21,399 elements before ext_fuzz290, 621 / 21,471 after (the
four documented names added there: csf2rsf, planerot,
qrdelete, qrinsert; the denominator grows because their
subsections then count).  Remaining mismatches are the
catalogued defects D1-D7 in fuzz290-fa.md, pinned below as
expectedFailure.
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


class TestLinearAlgebraGreen290(unittest.TestCase):
    def test_new_documented_names(self):
        e = env("[G,y]=planerot([3;4]);")
        np.testing.assert_allclose(np.asarray(e["G"], float),
                                   [[0.6, 0.8], [-0.8, 0.6]])
        np.testing.assert_allclose(np.asarray(e["y"], float),
                                   [[5], [0]])
        e = env("[G,y]=planerot([0;0]);")
        np.testing.assert_allclose(np.asarray(e["G"], float), np.eye(2))
        with self.assertRaises(Exception):
            env("[G,y]=planerot([1;2;3]);")

        A = np.array([[0.0, -1, 0], [1, 0, 0], [0, 0, 2]])
        e = env("[Uc,Tc]=schur([0 -1;1 0],'complex'); "
                "[U,T]=csf2rsf(Uc,Tc);")
        U, T = np.asarray(e["U"], float), np.asarray(e["T"], float)
        np.testing.assert_allclose(U @ T @ U.T,
                                   [[0, -1], [1, 0]], atol=1e-12)
        np.testing.assert_allclose(U.T @ U, np.eye(2), atol=1e-12)
        e = env("[Uc,Tc]=schur([0 -1 0;1 0 0;0 0 2],'complex'); "
                "[U,T]=csf2rsf(Uc,Tc);")
        U, T = np.asarray(e["U"], float), np.asarray(e["T"], float)
        np.testing.assert_allclose(U @ T @ U.T, A, atol=1e-10)
        self.assertAlmostEqual(T[2, 1], 0.0, places=10)
        with self.assertRaises(Exception):
            env("[U,T]=csf2rsf(eye(2),[1i 0;0 2i]);")

        e = env("[Q,R]=qr([1 2 3;4 5 6;7 8 10]); "
                "[Q1,R1]=qrdelete(Q,R,2);")
        Q1, R1 = np.asarray(e["Q1"], float), np.asarray(e["R1"], float)
        self.assertEqual(Q1.shape, (3, 3))
        self.assertEqual(R1.shape, (3, 2))
        np.testing.assert_allclose(
            Q1 @ R1, [[1, 3], [4, 6], [7, 10]], atol=1e-10)
        np.testing.assert_allclose(np.tril(R1, -1), 0, atol=1e-12)

        e = env("[Q,R]=qr([1 2;3 4;5 6],'econ'); "
                "[Q1,R1]=qrinsert(Q,R,2,[1;0;0]);")
        Q1, R1 = np.asarray(e["Q1"], float), np.asarray(e["R1"], float)
        self.assertEqual(Q1.shape, (3, 3))
        self.assertEqual(R1.shape, (3, 3))
        np.testing.assert_allclose(
            Q1 @ R1, [[1, 1, 2], [3, 0, 4], [5, 0, 6]], atol=1e-10)
        np.testing.assert_allclose(np.tril(R1, -1), 0, atol=1e-12)
        with self.assertRaises(Exception):
            env("[Q,R]=qr([1 2;3 4]); [Q1,R1]=qrdelete(Q,R,3);")
        with self.assertRaises(Exception):
            env("[Q,R]=qr([1 2;3 4]); [Q1,R1]=qrinsert(Q,R,1,[1;2;3]);")

    def test_exact_existing_families(self):
        np.testing.assert_allclose(val("x=det([1 2;3 4]);"), [[-2]])
        np.testing.assert_allclose(val("x=inv([2 0;0 4]);"),
                                   [[0.5, 0], [0, 0.25]])
        np.testing.assert_allclose(val("x=pinv(diag([2 0.001]),0.01);"),
                                   [[0.5, 0], [0, 0]])
        self.assertEqual(val("x=rank([1 2;2 4]);")[0, 0], 1)
        self.assertEqual(val("x=norm([3 4],-inf);")[0, 0], 3)
        self.assertEqual(val("x=cond([1 0;0 0.001]);")[0, 0], 1000)
        np.testing.assert_allclose(val("x=chol([4 99;2 3],'lower');"),
                                   [[2, 0], [1, np.sqrt(2)]])
        self.assertEqual(val("[R,p]=chol([1 2;2 1]); x=p;")[0, 0], 2)
        e = env("[L,U,P]=lu([0 1;1 0]);")
        np.testing.assert_allclose(
            np.asarray(e["P"], float) @ [[0, 1], [1, 0]],
            np.asarray(e["L"], float) @ np.asarray(e["U"], float))
        e = env("[Q,R,E]=qr([1 2;3 4],'vector');")
        self.assertEqual(sorted(np.asarray(e["E"]).ravel()), [1, 2])
        np.testing.assert_allclose(val("x=svd(diag([3 2]));"),
                                   [[3], [2]])
        np.testing.assert_allclose(
            np.sort(val("x=eig([2 1;1 2]);").ravel()), [1, 3])
        np.testing.assert_allclose(val("x=[2 0;0 4]\\[2;8];"),
                                   [[1], [2]])
        self.assertEqual(val("x=size(null([1 0 0;0 1 0]));").tolist(),
                         [[3, 1]])
        self.assertAlmostEqual(
            val("x=subspace([1;0],[0;1]);")[0, 0], np.pi / 2)


class TestCoreDefects290(unittest.TestCase):
    def test_d1_inv_singular_warns_inf(self):
        got = val("x=inv([1 2;2 4]);")
        self.assertTrue(np.all(~np.isfinite(got)))

    def test_d2_mldivide_linsolve_singular_warns_inf(self):
        got = val("x=[1 2;2 4]\\[1;2];")
        self.assertTrue(np.all(~np.isfinite(got)))
        got = val("x=linsolve([1 2;2 4],[1;2]);")
        self.assertTrue(np.all(~np.isfinite(got)))

    def test_d3_balance_noscale(self):
        e = env("[T,B]=balance([0 1;2 0],'noscale');")
        T = np.asarray(e["T"], float)
        np.testing.assert_allclose(T @ T.T, np.eye(2))
        np.testing.assert_allclose(np.abs(T),
                                   (np.abs(T) > 0).astype(float))

    def test_d4_schur_generalised(self):
        e = env("[AA,BB,Q,Z]=schur([1 2;3 4],eye(2));")
        AA = np.asarray(e["AA"], float)
        Q, Z = np.asarray(e["Q"], float), np.asarray(e["Z"], float)
        np.testing.assert_allclose(Q @ AA @ Z.T, [[1, 2], [3, 4]],
                                   atol=1e-10)

    def test_d5_hess_generalised(self):
        e = env("[AA,BB,Q,Z]=hess([1 2;3 4],eye(2));")
        AA = np.asarray(e["AA"], float)
        BB = np.asarray(e["BB"], float)
        Q, Z = np.asarray(e["Q"], float), np.asarray(e["Z"], float)
        np.testing.assert_allclose(Q @ AA @ Z.T, [[1, 2], [3, 4]],
                                   atol=1e-10)
        np.testing.assert_allclose(np.tril(BB, -1), 0, atol=1e-12)

    def test_d6_empty_hess_schur_balance(self):
        self.assertEqual(val("x=size(hess([]));").tolist(), [[0, 0]])
        self.assertEqual(
            val("[U,T]=schur([]); x=size(T);").tolist(), [[0, 0]])
        self.assertEqual(val("x=size(balance([]));").tolist(), [[0, 0]])

    def test_d7_det_inv_text_and_extra_arg(self):
        with self.assertRaises(mr.EvalError):
            env("x=det('a');")
        with self.assertRaises(mr.EvalError):
            env("x=inv('a');")
        with self.assertRaises(Exception):
            env("x=det([1 2;3 4],5);")
        with self.assertRaises(Exception):
            env("x=inv([1 2;3 4],5);")


if __name__ == "__main__":
    unittest.main()
