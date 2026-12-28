#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 362 guard: sparse family fuzz (fuzz362_scratch.py,
25775 elements, 3 seeds, scipy.sparse reference): 64 mismatched
before ext_fuzz362, 61 after; the delta is the one missing
documented name, gplot.  The residue was catalogued D1-D4 in
fuzz362-fa.md; step 365 checked each claim against the
MathWorks pages, fixed D3 and the real Bin-truncation defect
under D4 (fuzz 61 -> 38), and rejected D1, D2 and the D4
alignment claim, so the pins below now assert the documented
contract.  See ext_compat365.py / test_compat365.py.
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
    return np.asarray(env(src)[var], dtype=float)


class TestGplot362(unittest.TestCase):
    def test_exists_and_validates(self):
        self.assertEqual(val("x=exist('gplot');")[0, 0], 5)
        env("gplot(sparse([0 1;1 0]),[0 0;1 1]);")
        env("gplot([0 1;1 0],[0 0;1 1],'-*');")
        with self.assertRaises(mr.EvalError):
            env("gplot([0 1 0;1 0 1],[0 0;1 1]);")  # not square
        with self.assertRaises(mr.EvalError):
            env("gplot([0 1;1 0],[0 0;1 1;2 2]);")  # xy not n-by-2
        with self.assertRaises(mr.EvalError):
            env("gplot([0 1;1 0],[0 0;1 1],3);")  # LineSpec char

    def test_sparse_core_spot_checks(self):
        # scipy-verified spot values from the fuzz sections
        self.assertEqual(
            val("S=sparse([1 2],[2 1],[5 6],2,2); x=full(S);")
            .tolist(), [[0, 5], [6, 0]])
        self.assertEqual(
            val("x=spdiags(sparse([1 2 3;4 5 6;7 8 9]),1);")
            .ravel().tolist(), [0, 2, 6])
        self.assertEqual(
            val("x=nnz(sparse([1 0;0 2]));")[0, 0], 2)


class TestCatalogued362(unittest.TestCase):
    # D1 rejected (step 365): a scalar full operand makes
    # mtimes equivalent to .*, so the result stays sparse;
    # a nonscalar full operand returns full, as documented.
    def test_d1_scalar_times_sparse_is_sparse(self):
        self.assertTrue(bool(
            env("x=[0]*sparse([0 1 0]); y=issparse(x);")["y"]
            .ravel()[0]))
        self.assertFalse(bool(
            env("x=[2 0;0 2]*sparse([0 1;1 0]); y=issparse(x);")
            ["y"].ravel()[0]))

    # D2 rejected (step 365): a negative dimension is treated
    # as 0 (speye page, verbatim), sparse follows the same
    # size convention.
    def test_d2_negative_size_is_zero(self):
        self.assertEqual(val("S=sparse(-1,3); x=size(S);")
                         .ravel().tolist(), [0, 3])
        self.assertEqual(val("S=speye(-2); x=size(S);")
                         .ravel().tolist(), [0, 0])

    # D3 fixed (step 365): nnz counts nonzero code points.
    def test_d3_nnz_char(self):
        self.assertEqual(val("x=nnz('abc');")[0, 0], 3)

    # D4 alignment rejected, Bin truncation fixed (step 365):
    # for m < n superdiagonals come from the upper part of the
    # column and subdiagonals from the lower part, and Bin
    # rows past min(m,n) are not referenced.
    def test_d4_spdiags_rectangular(self):
        self.assertEqual(
            val("x=spdiags(sparse([0 1 0.5;0 0 0]),1);")
            .ravel().tolist(), [1, 0])
        self.assertEqual(
            val("S=spdiags([4;0],-1,2,3); x=full(S);").tolist(),
            [[0, 0, 0], [0, 0, 0]])
        self.assertEqual(
            val("S=spdiags([2;-1;1;3],1,2,3); x=full(S);")
            .tolist(), [[0, 2, 0], [0, 0, -1]])


if __name__ == "__main__":
    unittest.main()
