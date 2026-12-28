#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 365 guard: sparse defects D1..D4 (fuzz362-fa.md).

Witness: fuzz362_scratch.py (seeds 362362/2718/42, scipy.sparse
+ documented MathWorks contract): 61/25775 mismatched elements
before ext_compat365, 38/25775 after (delta: D3 3 plus the
real Bin-truncation defect under D4, 20).  The 38 residue is
the rejected catalogue claims, checked against MathWorks:

- D1 (11): only scalar (1-by-1) full operands mismatched;
  mtimes with a scalar input is equivalent to .* and a
  structurally sparse mixed result stays sparse, so
  [0]*sparse([0 1 0]) is sparse.  Nonscalar full*sparse and
  sparse*full are already full, as documented.
- D2 (6): the speye page says a negative dimension "is treated
  as 0"; sparse(m,n) follows the same size convention.
- D4 (41): spdiags alignment reverses when m < n (super from
  the upper part of the column, sub from the lower); the fuzz
  reference used the square alignment for every shape.  The
  documented 5-by-6 extraction example and the 6-by-6 / 5-by-6
  Bin examples from the spdiags page are pinned verbatim below.
  Those examples exposed one real defect on the surface: Bin
  rows past min(m,n) are not referenced, but the core took the
  aligned part from the full column, shifting diagonals for a
  longer Bin (the fuzz always fed min(m,n)+2 rows).  Fixed by
  truncating Bin before delegating; two guard tests failed
  before the fix (documented example and the shape grid).

D3 (3) was real and is fixed: nnz('abc') counts nonzero code
points (before: 1, and nonzeros/nzmax on char leaked raw
Python errors).  Expected values are recomputed in plain
Python or copied from the documented examples, not the code.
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


def flag(src, var="x"):
    return bool(np.asarray(env(src)[var]).ravel()[0])


class TestD1ScalarTimesSparse(unittest.TestCase):
    """Rejected claim: scalar*sparse is sparse by contract."""

    def test_scalar_both_orders_stay_sparse(self):
        self.assertTrue(flag("x=issparse([0]*sparse([0 1 0]));"))
        self.assertTrue(flag("x=issparse(2*sparse([0 1;1 0]));"))
        self.assertTrue(flag("x=issparse(sparse([0 1;1 0])*2);"))
        self.assertEqual(
            val("S=2*sparse([0 1;1 0]); x=full(S);").tolist(),
            [[0, 2], [2, 0]])

    def test_nonscalar_full_both_orders_is_full(self):
        self.assertFalse(flag(
            "x=issparse([2 0;0 2]*sparse([0 1;1 0]));"))
        self.assertFalse(flag(
            "x=issparse(sparse([0 1;1 0])*[2 0;0 2]);"))
        self.assertEqual(
            val("x=[2 0;0 2]*sparse([0 1;1 0]);").tolist(),
            [[0, 2], [2, 0]])
        self.assertEqual(
            val("x=sparse([1 2;3 4])*[1;1];").ravel().tolist(),
            [3, 7])


class TestD2NegativeSizes(unittest.TestCase):
    """Rejected claim: a negative dimension is treated as 0."""

    def test_sparse_and_speye_negative_is_zero(self):
        self.assertEqual(val("S=sparse(-1,3); x=size(S);")
                         .ravel().tolist(), [0, 3])
        self.assertEqual(val("S=sparse(3,-1); x=size(S);")
                         .ravel().tolist(), [3, 0])
        self.assertEqual(val("S=speye(-2); x=size(S);")
                         .ravel().tolist(), [0, 0])
        self.assertEqual(val("S=speye([-2 3]); x=size(S);")
                         .ravel().tolist(), [0, 3])
        self.assertTrue(flag("x=issparse(sparse(-1,3));"))

    def test_spalloc_keeps_its_error(self):
        with self.assertRaises(mr.EvalError):
            env("x=spalloc(2,2,-1);")


class TestD3NnzChar(unittest.TestCase):
    def test_nnz_counts_nonzero_code_points(self):
        self.assertEqual(val("x=nnz('abc');")[0, 0], 3)
        self.assertEqual(val("x=nnz('a b');")[0, 0], 3)
        self.assertEqual(val("x=nnz('');")[0, 0], 0)
        # only char(0) is a zero code point
        self.assertEqual(
            val("x=nnz(char([97 0 98 0 99]));")[0, 0], 3)

    def test_nonzeros_and_nzmax_char(self):
        self.assertEqual(val("x=nonzeros('abc');").ravel().tolist(),
                         [97, 98, 99])
        self.assertEqual(
            val("x=nonzeros(char([97 0 98]));").ravel().tolist(),
            [97, 98])
        self.assertEqual(val("x=nzmax('abc');")[0, 0], 3)
        # documented invariant length(nonzeros(A)) == nnz(A)
        e = env("x=length(nonzeros('a b')); y=nnz('a b');")
        self.assertEqual(float(e["x"].ravel()[0]),
                         float(e["y"].ravel()[0]))

    def test_nonchar_forms_unchanged(self):
        self.assertEqual(val("x=nnz([0 5 0 7]);")[0, 0], 2)
        self.assertEqual(val("x=nnz(sparse([1 0;0 2]));")[0, 0], 2)
        self.assertEqual(
            val("x=nonzeros(sparse([0 3;4 0]));").ravel().tolist(),
            [4, 3])
        self.assertEqual(val("x=nzmax(spalloc(3,3,7));")[0, 0], 7)


def doc_extract(A, d):
    """Documented spdiags extraction, recomputed from the rule:
    min(m,n) rows; m>=n pads superdiagonals at the top and
    subdiagonals at the bottom, m<n reverses both."""
    A = np.asarray(A, dtype=float)
    m, n = A.shape
    rows = min(m, n)
    diag = [A[i, i + d] for i in range(m) if 0 <= i + d < n]
    col = np.zeros(rows)
    if (m >= n and d > 0) or (m < n and d < 0):
        col[rows - len(diag):] = diag
    else:
        col[:len(diag)] = diag
    return col


def doc_build(bcol, d, m, n):
    """Documented spdiags construction: a column longer than
    its diagonal truncates from the lower part for
    superdiagonals when m>=n (subdiagonals when m<n), from the
    upper part otherwise.  Rows of Bin past min(m,n) are not
    referenced (the documented 5-by-6 example feeds a 6-row
    Bin and only its first five rows appear)."""
    bcol = list(bcol)[:min(m, n)]
    pos = [(i, i + d) for i in range(m) if 0 <= i + d < n]
    take = min(len(pos), len(bcol))
    if (m >= n and d > 0) or (m < n and d < 0):
        vals = bcol[len(bcol) - take:] if take else []
        pos = pos[len(pos) - take:] if take else []
    else:
        vals = bcol[:take]
        pos = pos[:take]
    M = np.zeros((m, n))
    for (i, j), v in zip(pos, vals):
        M[i, j] = v
    return M


def fmt(A):
    A = np.asarray(A, dtype=float)
    return "[" + ";".join(
        " ".join(repr(float(x)) for x in row) for row in A) + "]"


class TestD4SpdiagsAlignment(unittest.TestCase):
    """Rejected claim: rectangular alignment follows the docs."""

    def test_catalogue_examples_are_documented_values(self):
        self.assertEqual(
            val("x=spdiags(sparse([0 1 0.5;0 0 0]),1);")
            .ravel().tolist(), [1, 0])
        self.assertEqual(
            val("S=spdiags([4;0],-1,2,3); x=full(S);").tolist(),
            [[0, 0, 0], [0, 0, 0]])
        # square alignment is unchanged
        self.assertEqual(
            val("x=spdiags(sparse([1 2 3;4 5 6;7 8 9]),1);")
            .ravel().tolist(), [0, 2, 6])

    def test_documented_5by6_extraction_example(self):
        # verbatim from the MathWorks spdiags page
        e = env("A=[0 5 0 10 0 0;0 0 6 0 11 0;3 0 0 7 0 12;"
                "1 4 0 0 8 0;0 2 5 0 0 9]; [B,d]=spdiags(A);")
        self.assertEqual(np.asarray(e["B"], dtype=float).tolist(),
                         [[0, 0, 5, 10], [0, 0, 6, 11],
                          [0, 3, 7, 12], [1, 4, 8, 0],
                          [2, 5, 9, 0]])
        self.assertEqual(np.asarray(e["d"], dtype=float)
                         .ravel().tolist(), [-3, -2, 1, 3])

    def test_documented_bin_truncation_examples(self):
        # verbatim from the MathWorks spdiags page: Bin columns
        # 1..6, d = [-4 -2 -1 0 3 4 5], square then m < n
        src = ("Bin=repmat((1:6)',[1 7]);"
               "d=[-4 -2 -1 0 3 4 5];")
        self.assertEqual(
            val(src + "A=spdiags(Bin,d,6,6); x=full(A);").tolist(),
            [[1, 0, 0, 4, 5, 6], [1, 2, 0, 0, 5, 6],
             [1, 2, 3, 0, 0, 6], [0, 2, 3, 4, 0, 0],
             [1, 0, 3, 4, 5, 0], [0, 2, 0, 4, 5, 6]])
        self.assertEqual(
            val(src + "A=spdiags(Bin,d,5,6); x=full(A);").tolist(),
            [[1, 0, 0, 1, 1, 1], [2, 2, 0, 0, 2, 2],
             [3, 3, 3, 0, 0, 3], [0, 4, 4, 4, 0, 0],
             [5, 0, 5, 5, 5, 0]])

    def test_grid_against_documented_rule(self):
        rng = np.random.default_rng(365365)
        for m in range(1, 7):
            for n in range(1, 7):
                A = rng.integers(-3, 4, size=(m, n)).astype(float)
                for d in range(-3, 4):
                    got = val("x=spdiags(sparse(%s),%d);"
                              % (fmt(A), d)).ravel()
                    self.assertEqual(
                        got.tolist(), doc_extract(A, d).tolist(),
                        "extract %dx%d d=%d" % (m, n, d))
                    bcol = [float(v) for v in
                            rng.integers(1, 9, size=min(m, n) + 2)]
                    got = val("S=spdiags(%s,%d,%d,%d); x=full(S);"
                              % (fmt(np.array(bcol).reshape(-1, 1)),
                                 d, m, n))
                    self.assertEqual(
                        got.tolist(),
                        doc_build(bcol, d, m, n).tolist(),
                        "build %dx%d d=%d" % (m, n, d))


if __name__ == "__main__":
    unittest.main()
