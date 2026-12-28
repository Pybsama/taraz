#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 linear-algebra fuzz (step 126).

Witness: fuzz_lane2_126.py, seeded differential fuzzing against
independent NumPy recomputation. Seed 126126: 1587 cases, 39
mismatches, all in the four defect classes pinned below as
expectedFailure (20 diag-scalar, 14 pinv-tol, 3 rank-empty,
2 qr-empty); seed 777: 1592 cases, 36 mismatches, same classes.
Everything else agreed: det, inv, eig (symmetric/general/complex),
svd, chol, qr/lu reconstruction, cond 1/2/inf/fro, norm variants,
rank, pinv default, trace, tril/triu, kron, blkdiag -- across
1x1/rectangular/singular/ill-conditioned/integer/scaled/complex.

Defects (Lane 2 barred from editing mr.py in this run):
1. pinv(A,tol): tol applied RELATIVE (cutoff = tol*||A||_2);
   MATLAB tol is absolute. Silent wrong values.
2. diag(scalar,k~=0): returns 0x1 empty; MATLAB inserts into a
   (1+|k|) square. diag(vector,k) with length>=2 is correct.
3. rank(empty): raw NumPy reduction error; MATLAB rank([])=0.
   Sibling det/trace/norm/cond/svd/eig/pinv/lu/chol handle empty.
4. qr(empty): raw LAPACK geqrf error; MATLAB returns 0x0 factors.
"""
import unittest

import numpy as np

import mr


def val(src):
    return np.asarray(mr.run_source(src).env["y"], dtype=float)


class TestLinalgAgreement(unittest.TestCase):
    """Fixed-seed regression subset: Taraz vs NumPy, must stay green."""

    def test_subset(self):
        rng = np.random.default_rng(126)
        for _ in range(12):
            A = rng.standard_normal((4, 4))
            src = "A=[" + "; ".join(
                " ".join(f"{x:.17g}" for x in row) for row in A) + "];"
            env = mr.run_source(
                src + "yd=det(A); yi=inv(A); ys=svd(A); ye=eig(A);"
                      "yc=cond(A); [Q,R]=qr(A); yq=Q*R;"
                      "[L,U]=lu(A); yl=L*U; yp=pinv(A);").env
            np.testing.assert_allclose(env["yd"], [[np.linalg.det(A)]],
                                       rtol=1e-9, atol=1e-9)
            np.testing.assert_allclose(env["yi"], np.linalg.inv(A),
                                       rtol=1e-9, atol=1e-9)
            np.testing.assert_allclose(
                np.asarray(env["ys"]).ravel(),
                np.linalg.svd(A, compute_uv=False), rtol=1e-9, atol=1e-9)
            np.testing.assert_allclose(
                np.sort_complex(np.asarray(env["ye"]).ravel()),
                np.sort_complex(np.linalg.eigvals(A)), atol=1e-8)
            np.testing.assert_allclose(env["yc"], [[np.linalg.cond(A)]],
                                       rtol=1e-8)
            np.testing.assert_allclose(env["yq"], A, atol=1e-10)
            np.testing.assert_allclose(env["yl"], A, atol=1e-10)
            np.testing.assert_allclose(env["yp"], np.linalg.pinv(A),
                                       rtol=1e-9, atol=1e-9)


class TestDefects(unittest.TestCase):
    
    def test_pinv_tol_is_absolute(self):
        # MATLAB: pinv(diag([3 1]),0.5) = diag([1/3 1]);
        # Taraz cutoff 0.5*||A||=1.5 kills sv=1 -> diag([1/3 0]).
        np.testing.assert_allclose(
            val("y=pinv(diag([3 1]),0.5);"), np.diag([1 / 3, 1.0]))

    
    def test_pinv_tol_large(self):
        # MATLAB: pinv(diag([30 10]),2) = diag([1/30 1/10]);
        # Taraz returns all zeros (cutoff 2*30=60).
        np.testing.assert_allclose(
            val("y=pinv(diag([30 10]),2);"), np.diag([1 / 30, 1 / 10]))

    
    def test_diag_scalar_offset(self):
        # MATLAB: diag(5,1) = [0 5; 0 0]; Taraz returns 0x1 empty.
        np.testing.assert_array_equal(
            val("y=diag(5,1);"), np.array([[0.0, 5.0], [0.0, 0.0]]))

    
    def test_rank_empty(self):
        # MATLAB: rank([]) = 0; Taraz raises raw NumPy reduction error.
        self.assertEqual(float(val("y=rank([]);")[0, 0]), 0.0)

    
    def test_qr_empty(self):
        # MATLAB: [Q,R]=qr([]) gives 0x0 factors; Taraz raises LAPACK error.
        np.testing.assert_array_equal(
            val("[Q,R]=qr([]); y=size(Q);"), np.array([[0.0, 0.0]]))


if __name__ == "__main__":
    unittest.main()
