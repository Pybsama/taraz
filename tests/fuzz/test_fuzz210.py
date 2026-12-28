#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 210 guard: linear-algebra family (eig, svd, qr, lu,
chol, pinv, rank, cond).

Witness: fuzz_210.py, seeded differential fuzz against
NumPy/SciPy + documented MathWorks contract -- 2,060 cases
on each of seeds 210210/2718/42, mismatches 522/542/533
(1,597/6,180).  The ordinary contract is exact (values,
residuals, normalisations, factor shapes, chol flag,
error contract: 0 mismatches); every mismatch is a core
mr.py defect an ext module cannot override (the loader
raises on a name collision), classified in ext_fuzz210.py.

TestLinalgGreen pins the correct behaviour.
TestCoreDefects210 encodes the correct MATLAB behaviour
per defect class (red until the coordinator patches mr.py):
  1. eig 'chol'/'qz' algorithm (+ outputForm combination).
  2. eig one-output 'matrix' form.
  3. eig exact symmetry detection; Hermitian-definite
     B-orthonormal V.
  4. Inf input to eig/svd/rank is an error.
  5. svd outputForm 'vector'/'matrix'.
  6. svd(A,0) full when m <= n.
  7. qr 'matrix' form; qr(A,0) permutation vector.
  8. qr/lu nonfinite input returns NaN factors.
  9. lu empty rectangular shapes.
 10. pinv complex with explicit tol.
 11. pinv default tol = max(size)*eps(norm(A)).
 12. pinv keeps sv == tol.
 13. pinv nonfinite input returns NaN.
 14. rank default tol = max(size)*eps(norm(A)).
 15. cond empty = 0, nonfinite = NaN, tiny sv finite.
 16. String-scalar options ("econ" etc.).
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


class TestLinalgGreen(unittest.TestCase):
    def test_eig_pair(self):
        e = env("[V,D,W]=eig([1 2;3 4]);")
        A = np.array([[1.0, 2.0], [3.0, 4.0]])
        self.assertTrue(np.allclose(A @ e["V"], e["V"] @ e["D"]))
        self.assertTrue(np.allclose(
            e["W"].T @ A, e["D"] @ e["W"].T))
        self.assertTrue(np.allclose(
            np.linalg.norm(e["V"], axis=0), 1))
        e = env("[V,D,W]=eig([2 1;1 2]);")
        self.assertTrue(np.allclose(e["V"].T @ e["V"], np.eye(2)))
        self.assertTrue(np.allclose(e["W"], e["V"]))
        self.assertTrue(np.allclose(sorted(np.diag(e["D"])),
                                    [1, 3]))

    def test_svd_qr_lu_factors(self):
        A = np.array([[1.0, 2, 3], [4, 5, 6], [7, 8, 10],
                      [2, 0, 1]])
        e = env("[U,S,V]=svd([1 2 3;4 5 6;7 8 10;2 0 1],'econ');")
        self.assertEqual(e["U"].shape, (4, 3))
        self.assertTrue(np.allclose(
            e["U"] @ e["S"] @ e["V"].T, A))
        self.assertTrue(np.all(np.diff(np.diag(e["S"])) <= 0))
        e = env("[Q,R,P]=qr([1 2;3 4;5 6]);")
        self.assertTrue(np.allclose(
            e["Q"] @ e["R"],
            np.array([[1.0, 2], [3, 4], [5, 6]]) @ e["P"]))
        self.assertTrue(np.all(
            np.diff(np.abs(np.diag(e["R"]))) <= 1e-12))
        e = env("[L,U,p]=lu([0 1;2 3],'vector');")
        self.assertTrue(np.allclose(
            e["L"] @ e["U"],
            np.array([[0.0, 1], [2, 3]])[
                [int(v) - 1 for v in e["p"].ravel()]]))
        self.assertTrue(np.allclose(np.diag(e["L"]), 1))

    def test_chol(self):
        e = env("[R,p]=chol([4 2;2 3]);")
        self.assertEqual(e["p"][0, 0], 0)
        self.assertTrue(np.allclose(
            e["R"].T @ e["R"], [[4, 2], [2, 3]]))
        self.assertTrue(np.all(np.diag(e["R"]) > 0))
        e = env("L=chol([4 999;2 3],'lower');")
        self.assertTrue(np.allclose(
            e["L"] @ e["L"].T, [[4, 2], [2, 3]]))
        e = env("[R,p]=chol([1 2;2 1]);")
        self.assertEqual(e["p"][0, 0], 2)
        self.assertEqual(e["R"].shape, (1, 1))
        with self.assertRaises(mr.EvalError):
            mr.run_source("R=chol([1 2;2 1]);")

    def test_pinv_rank_cond_ordinary(self):
        e = env("B=pinv([1 2;3 4]);r=rank([1 2;2 4]);"
                "c=cond(diag([1 0.01]));")
        self.assertTrue(np.allclose(
            e["B"], np.linalg.inv([[1, 2], [3, 4]])))
        self.assertEqual(e["r"][0, 0], 1)
        self.assertAlmostEqual(e["c"][0, 0], 100.0)
        e = env("c=cond([1 2;2 4]);")
        self.assertTrue(math.isinf(e["c"][0, 0]))

    def test_errors(self):
        for src in ("d=eig([1 2 3;4 5 6]);",
                    "d=eig([NaN 0;0 1]);",
                    "s=svd([NaN 1;2 3]);",
                    "[a,b,c,d]=svd(eye(2));",
                    "[Q,R]=qr(eye(2),'bogus');",
                    "R=chol([1 2 3;4 5 6]);",
                    "c=cond([1 2;3 4;5 6],1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)


class TestCoreDefects210(unittest.TestCase):
    def test_1_eig_algorithm(self):
        e = env("[V,D]=eig([2 1;1 2],eye(2),'qz');")
        self.assertTrue(np.allclose(
            sorted(np.diag(e["D"])), [1, 3]))
        e = env("[V,d]=eig([2 1;1 2],eye(2),'chol','vector');")
        self.assertEqual(e["d"].shape, (2, 1))
        self.assertTrue(np.allclose(sorted(e["d"].ravel()),
                                    [1, 3]))

    def test_2_eig_matrix_form_one_output(self):
        e = env("D=eig([2 1;1 2],'matrix');")
        self.assertEqual(e["D"].shape, (2, 2))
        self.assertTrue(np.allclose(sorted(np.diag(e["D"])),
                                    [1, 3]))

    def test_3_eig_symmetry_detection(self):
        e = env("d=eig([0 1000;1000.005 0]);")
        self.assertTrue(np.allclose(
            sorted(e["d"].ravel()),
            [-1000.002499996875, 1000.002499996875],
            atol=1e-9))
        e = env("[V,D]=eig([2 1i;-1i 3],[2 0;0 1]);")
        B = np.diag([2.0, 1.0])
        self.assertTrue(np.allclose(
            e["V"].conj().T @ B @ e["V"], np.eye(2),
            atol=1e-10))

    def test_4_nonfinite_eig_svd_rank(self):
        for src in ("d=eig([Inf 0;0 1]);",
                    "s=svd([Inf 1;2 3]);",
                    "r=rank([Inf 1;2 3]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_5_svd_outputform(self):
        e = env("[U,S,V]=svd([1 2 3;4 5 6],'vector');")
        self.assertEqual(e["S"].shape, (2, 1))
        e = env("S=svd([1 2 3;4 5 6],'matrix');")
        self.assertEqual(e["S"].shape, (2, 3))
        e = env("[U,S,V]=svd([1 2;3 4;5 6],'econ','vector');")
        self.assertEqual(e["S"].shape, (2, 1))

    def test_6_svd_zero_form_wide(self):
        e = env("[U,S,V]=svd([1 2 3;4 5 6],0);")
        self.assertEqual(e["S"].shape, (2, 3))
        self.assertEqual(e["V"].shape, (3, 3))
        e = env("[U,S,V]=svd([1 2;3 4;5 6],0);")
        self.assertEqual(e["S"].shape, (2, 2))  # m > n: econ

    def test_7_qr_matrix_and_zero_form(self):
        e = env("[Q,R,P]=qr([1 2;3 4;5 6],'matrix');")
        self.assertEqual(e["P"].shape, (2, 2))
        e = env("[Q,R,p]=qr([1 2;3 4;5 6],0);")
        self.assertEqual(e["p"].shape, (1, 2))
        self.assertEqual(sorted(int(v) for v in e["p"].ravel()),
                         [1, 2])

    def test_8_qr_lu_nonfinite(self):
        e = env("[Q,R]=qr([NaN 1;2 3]);")
        self.assertTrue(np.any(np.isnan(e["Q"]))
                        or np.any(np.isnan(e["R"])))
        e = env("[L,U]=lu([Inf 1;2 3]);")
        self.assertTrue(np.any(np.isnan(e["L"]))
                        or np.any(np.isnan(e["U"])))

    def test_9_lu_empty_rectangular(self):
        e = env("[L,U,P]=lu(zeros(3,0));")
        self.assertEqual(e["L"].shape, (3, 0))
        self.assertEqual(e["U"].shape, (0, 0))
        self.assertTrue(np.allclose(e["P"], np.eye(3)))
        e = env("[L,U,p]=lu(zeros(3,0),'vector');")
        self.assertTrue(np.allclose(e["p"], [[1, 2, 3]]))
        e = env("Y=lu(zeros(0,3));")
        self.assertEqual(e["Y"].shape, (0, 3))

    def test_10_pinv_complex_tol(self):
        e = env("B=pinv([1+1i 2;3 4-1i],0.01);")
        self.assertTrue(np.allclose(
            e["B"], [[-0.7 - 1.1j, 0.2 + 0.6j],
                     [0.3 + 0.9j, 0.2 - 0.4j]]))

    def test_11_pinv_default_tol(self):
        e = env("B=pinv(diag([1 5e-16]));")
        self.assertTrue(np.allclose(
            np.diag(e["B"]), [1, 2e15], rtol=1e-9))

    def test_12_pinv_boundary(self):
        e = env("B=pinv(diag([2 0.5]),0.5);")
        self.assertTrue(np.allclose(np.diag(e["B"]), [0.5, 2]))

    def test_13_pinv_nonfinite(self):
        for src in ("B=pinv([NaN 1;2 3]);",
                    "B=pinv([Inf 1;2 3]);"):
            e = env(src)
            self.assertEqual(e["B"].shape, (2, 2), src)
            self.assertTrue(np.all(np.isnan(e["B"])), src)

    def test_14_rank_default_tol(self):
        e = env("r=rank(diag([1.9 6e-16]));")
        self.assertEqual(e["r"][0, 0], 2)

    def test_15_cond_edge(self):
        self.assertEqual(env("c=cond([]);")["c"][0, 0], 0)
        self.assertTrue(math.isnan(
            env("c=cond([NaN 1;2 3]);")["c"][0, 0]))
        self.assertTrue(math.isnan(
            env("c=cond([Inf 1;2 3],1);")["c"][0, 0]))
        self.assertAlmostEqual(
            env("c=cond(diag([1 1e-17]));")["c"][0, 0],
            1e17, delta=1e9)

    def test_16_string_options(self):
        e = env('[U,S,V]=svd([1 2;3 4;5 6],"econ");')
        self.assertEqual(e["S"].shape, (2, 2))
        e = env('R=chol([4 2;2 3],"lower");')
        self.assertTrue(np.allclose(
            e["R"] @ e["R"].T, [[4, 2], [2, 3]]))
        e = env('c=cond([1 0;0 0.01],"fro");')
        self.assertGreater(e["c"][0, 0], 100)


if __name__ == "__main__":
    unittest.main()
