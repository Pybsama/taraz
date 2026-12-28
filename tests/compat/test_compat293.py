#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 293 guard: linear-algebra defects D1-D7 closed.

Witness: fuzz290_scratch.py (seeds 290290/2718/42 vs NumPy,
MathWorks contract) went 621 mismatches / 21,471 elements
before ext_compat293 to 0 / 22,191 after (denominator grows
by the 720 balance-'noscale' subsection elements that only
count once the option works).  The seven classes are the
catalogue in fuzz290-fa.md, previously pinned as
expectedFailure in test_fuzz290.py.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def run(src):
    return mr.run_source(src)


def env(src):
    return run(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=complex)


class TestD1InvSingular(unittest.TestCase):
    def test_singular_warns_nonfinite(self):
        for src in ("x=inv([1 2;2 4]);", "x=inv(zeros(3));",
                    "x=inv([1 0 0;0 1 0;1 1 0]);", "x=inv(0);"):
            r = run(src)
            got = np.asarray(r.env["x"], dtype=complex)
            self.assertTrue(np.all(~np.isfinite(got)), src)
            self.assertEqual(len(r.output), 1, src)
            self.assertIn("Warning", r.output[0])
        r = run("x=inv([1 2;2 4]); [w,id]=lastwarn;")
        self.assertEqual(r.env["id"], "taraz:singularMatrix")

    def test_nonsingular_and_edges_unchanged(self):
        np.testing.assert_allclose(val("x=inv([2 0;0 4]);"),
                                   [[0.5, 0], [0, 0.25]])
        np.testing.assert_allclose(
            val("x=inv(diag([1 1e-6]));"), [[1, 0], [0, 1e6]],
            rtol=1e-9)
        self.assertEqual(val("x=size(inv([]));").tolist(),
                         [[0, 0]])
        self.assertTrue(np.all(np.isnan(
            val("x=inv([NaN 0;0 1]);"))))
        with self.assertRaises(mr.EvalError):
            env("x=inv([1 2 3;4 5 6]);")


class TestD2SolveSingular(unittest.TestCase):
    def test_operator_function_linsolve_nonfinite(self):
        for src in ("x=[1 2;2 4]\\[1;2];",
                    "x=mldivide([1 2;2 4],[1;2]);",
                    "x=linsolve([1 2;2 4],[1;2]);",
                    "x=linsolve([1 2;2 4],[1;2],"
                    "struct('SYM',true));",
                    "x=[1 2;2 4]\\[1 2;3 4];"):
            r = run(src)
            got = np.asarray(r.env["x"], dtype=complex)
            self.assertTrue(np.all(~np.isfinite(got)), src)
            self.assertEqual(len(r.output), 1, src)
        r = run("[x,c]=linsolve([1 2;2 4],[1;2]);")
        self.assertEqual(np.asarray(r.env["c"]).tolist(), [[0.0]])
        got = val("x=[1 2;3 4]/[1 2;2 4];")
        self.assertTrue(np.all(~np.isfinite(got)))
        got = val("x=mrdivide([1 2],[1 2;2 4]);")
        self.assertTrue(np.all(~np.isfinite(got)))

    def test_rectangular_and_nonsingular_unchanged(self):
        # Over/underdetermined full-rank: exact core behaviour.
        np.testing.assert_allclose(
            val("x=[1 0;0 1;1 1]\\[1;2;2];"), [[2 / 3], [5 / 3]])
        e = env("A=[1 1 0;0 1 1]; x=A\\[2;2];")
        np.testing.assert_allclose(
            np.asarray(e["A"], float) @ np.asarray(e["x"], float),
            [[2], [2]])
        # Rectangular rank-deficient keeps warn + least squares
        # (only the square singular case is D2).
        r = run("x=[1 2;2 4;3 6]\\[1;2;3];")
        self.assertTrue(np.all(np.isfinite(
            np.asarray(r.env["x"], float))))
        self.assertEqual(len(r.output), 1)
        # Nonsingular square: no warning.
        r = run("x=[2 0;0 4]\\[2;8];")
        np.testing.assert_allclose(np.asarray(r.env["x"], float),
                                   [[1], [2]])
        self.assertEqual(r.output, [])
        # linsolve opts and rcond unchanged.
        np.testing.assert_allclose(
            val("x=linsolve([2 0;1 3],[2;4],struct('LT',true));"),
            [[1], [1]])
        e = env("[x,c]=linsolve(diag([2 4]),[2;8]);")
        self.assertAlmostEqual(float(np.asarray(e["c"])[0, 0]),
                               0.5)


class TestD3BalanceNoscale(unittest.TestCase):
    def test_noscale_is_permutation_only(self):
        for src in ("[T,B]=balance([0 1;2 0],'noscale');",
                    "[T,B]=balance([0 0 5;1 0 0;0 2 0],"
                    "'noscale');",
                    "[T,B]=balance([1 1000;0.001 2],'noscale');"):
            e = env(src)
            T = np.asarray(e["T"], float)
            B = np.asarray(e["B"], float)
            n = len(T)
            np.testing.assert_allclose(T @ T.T, np.eye(n),
                                       atol=1e-12)
            np.testing.assert_allclose(
                np.abs(T), (np.abs(T) > 0).astype(float))
            A = {"[T,B]=balance([0 1;2 0],'noscale');":
                 [[0, 1], [2, 0]]}.get(src)
            if A is not None:
                np.testing.assert_allclose(
                    np.linalg.inv(T) @ A @ T, B, atol=1e-12)

    def test_default_and_noperm_unchanged(self):
        for opt in ("", ",'noperm'"):
            e = env(f"[T,B]=balance([1 1000;0.001 2]{opt});")
            T = np.asarray(e["T"], float)
            B = np.asarray(e["B"], float)
            np.testing.assert_allclose(
                np.linalg.inv(T) @ [[1, 1000], [0.001, 2]] @ T,
                B, rtol=1e-9, atol=1e-9)
        with self.assertRaises(mr.EvalError):
            env("[T,B]=balance([1 2;3 4],'foo');")


class TestD4D5Generalised(unittest.TestCase):
    def check_gen(self, name, a_src, A, B):
        e = env(f"[AA,BB,Q,Z]={name}({a_src});")
        AA, BB, Q, Z = (np.asarray(e[k], dtype=complex)
                        for k in ("AA", "BB", "Q", "Z"))
        np.testing.assert_allclose(Q @ AA @ Z.conj().T, A,
                                   atol=1e-10)
        np.testing.assert_allclose(Q @ BB @ Z.conj().T, B,
                                   atol=1e-10)
        n = len(A)
        np.testing.assert_allclose(Q.conj().T @ Q, np.eye(n),
                                   atol=1e-10)
        np.testing.assert_allclose(Z.conj().T @ Z, np.eye(n),
                                   atol=1e-10)
        np.testing.assert_allclose(np.tril(BB, -1), 0, atol=1e-10)
        return AA

    def test_schur_generalised(self):
        AA = self.check_gen("schur", "[1 2;3 4],eye(2)",
                            [[1, 2], [3, 4]], np.eye(2))
        np.testing.assert_allclose(np.tril(AA, -2), 0, atol=1e-10)
        # Rotation pair: real quasi-triangular AA, BB triangular.
        AA = self.check_gen(
            "schur", "[0 -1 0;1 0 0;0 0 2],diag([1 2 3])",
            [[0, -1, 0], [1, 0, 0], [0, 0, 2]],
            np.diag([1.0, 2, 3]))
        np.testing.assert_allclose(np.tril(AA, -2), 0, atol=1e-10)
        # 'complex' flag: AA fully triangular.
        AA = self.check_gen(
            "schur", "[0 -1;1 0],eye(2),'complex'",
            [[0, -1], [1, 0]], np.eye(2))
        np.testing.assert_allclose(np.tril(AA, -1), 0, atol=1e-10)
        with self.assertRaises(mr.EvalError):
            env("[AA,BB,Q,Z]=schur([1 2;3 4],eye(3));")

    def test_hess_generalised(self):
        AA = self.check_gen("hess", "[1 2;3 4],eye(2)",
                            [[1, 2], [3, 4]], np.eye(2))
        np.testing.assert_allclose(np.tril(AA, -2), 0, atol=1e-10)
        A = np.array([[2.0, 1, 0], [1, 3, 1], [0, 1, 4]])
        AA = self.check_gen(
            "hess", "[2 1 0;1 3 1;0 1 4],diag([1 2 3])",
            A, np.diag([1.0, 2, 3]))
        np.testing.assert_allclose(np.tril(AA, -2), 0, atol=1e-10)
        with self.assertRaises(mr.EvalError):
            env("[AA,BB,Q,Z]=hess([1 2;3 4],'x');")

    def test_single_matrix_forms_unchanged(self):
        e = env("[U,T]=schur([0 -1;1 0],'complex');")
        U, T = (np.asarray(e[k], dtype=complex) for k in "UT")
        np.testing.assert_allclose(U @ T @ U.conj().T,
                                   [[0, -1], [1, 0]], atol=1e-12)
        np.testing.assert_allclose(np.tril(T, -1), 0, atol=1e-12)
        e = env("[P,H]=hess([1 2 3;4 5 6;7 8 10]);")
        P, H = (np.asarray(e[k], float) for k in "PH")
        np.testing.assert_allclose(
            P @ H @ P.T, [[1, 2, 3], [4, 5, 6], [7, 8, 10]],
            atol=1e-10)
        np.testing.assert_allclose(np.tril(H, -2), 0, atol=1e-12)


class TestD6Empty(unittest.TestCase):
    def test_empty_outputs(self):
        self.assertEqual(val("x=size(hess([]));").tolist(),
                         [[0, 0]])
        self.assertEqual(val("[P,H]=hess([]); x=size(P);").tolist(),
                         [[0, 0]])
        self.assertEqual(val("x=size(schur([]));").tolist(),
                         [[0, 0]])
        self.assertEqual(
            val("[U,T]=schur([]); x=size(T);").tolist(), [[0, 0]])
        self.assertEqual(val("x=size(balance([]));").tolist(),
                         [[0, 0]])
        self.assertEqual(
            val("[T,B]=balance([]); x=size(T);").tolist(),
            [[0, 0]])
        self.assertEqual(
            val("[AA,BB,Q,Z]=schur([],[]); x=size(Q);").tolist(),
            [[0, 0]])
        self.assertEqual(
            val("[AA,BB,Q,Z]=hess([],[]); x=size(Z);").tolist(),
            [[0, 0]])


class TestD7TextAndExtraArg(unittest.TestCase):
    def test_clean_errors(self):
        for src in ("x=det('a');", "x=inv('a');",
                    "x=det([1 2;3 4],5);", "x=inv([1 2;3 4],5);",
                    "x=det();", "x=inv();"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_det_unchanged(self):
        self.assertAlmostEqual(val("x=det([1 2;3 4]);")[0, 0], -2)
        self.assertEqual(val("x=det([]);")[0, 0], 1)
        self.assertTrue(np.isnan(val("x=det([1 NaN;3 4]);")[0, 0]))
        self.assertEqual(val("x=det([Inf 0;0 2]);")[0, 0], np.inf)


if __name__ == "__main__":
    unittest.main()
