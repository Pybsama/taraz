#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 238 guard: sparse-matrix family.

Witness: fuzz_238.py, seeded differential fuzz against
SciPy sparse, dense NumPy references for eigs/svds and
the documented MathWorks contract -- 505 cases on each
of seeds 238238/2718/42 (1,515 total), mismatches
487/1,515 before ext_fuzz238.py (all 72 spy/spparms
cases plus 18 of their error cases undefined, plus 397
core-defect cases) and 397/1,515 after, every remaining
mismatch a defect in mr.py classified in
ext_fuzz238.py.  spy and spparms were undefined and are
registered in ext_fuzz238.py.  Exact: construction,
nnz/nzmax/nonzeros/find/spones, speye/sprand/sprandn
contracts, spfun, arithmetic/concatenation/transpose
storage rules, indexing, mldivide/mrdivide, lu/chol
values, qr with E, eigs/svds values and flags, and the
error contract.

TestSparseGreen pins correct behaviour that already
holds (including the two new names).
TestCoreDefects238 encodes the correct MATLAB
behaviour per defect class (red until the coordinator
patches mr.py):
 1. S^p for p = 0, 2, 3 (raw ImportError leak).
 2. nzmax honours spalloc / sparse(...,nzmax).
 3. class/islogical of logical sparse.
 4. lu/chol/inv sparse storage, lu 4-output,
    chol 3-output.
 5. spdiags alignment, Bout rows, d column,
    spdiags(A,d), spdiags(B,d,A).
 6. sprand/sprandn reciprocal-condition argument.
 7. Unary/columnwise storage preservation.
 8. Binary sparse/sparse storage (./, .^, ==).
 9. Sparse logical mask indexing S(S~=0).
10. Integer-literal ./ parsing.
11. qr(sparse) without E: Q*R == S.
"""
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return mr.run_source(src).env[var]


def full(src, var="x"):
    v = val(src, var)
    return v.full() if hasattr(v, "full") else np.asarray(v)


class TestSparseGreen(unittest.TestCase):
    def test_construct_query(self):
        np.testing.assert_allclose(
            full("x=full(sparse([1 1 2],[1 1 2],[3 4 5]));"),
            [[7, 0], [0, 5]])
        np.testing.assert_allclose(
            val("x=[nnz(sparse([0 3;4 0])) "
                "issparse(sparse(eye(2))) "
                "issparse(full(sparse(eye(2))))];"),
            [[2, 1, 0]])
        np.testing.assert_allclose(
            val("[i,j,v]=find(sparse([0 3;4 0]));"
                "x=[i j v];"),
            [[2, 1, 4], [1, 2, 3]])
        np.testing.assert_allclose(
            val("x=nonzeros(sparse([0 3;4 0]));"), [[4], [3]])
        np.testing.assert_allclose(
            full("x=full(spones(sparse([0 -3;4 0])));"),
            [[0, 1], [1, 0]])

    def test_generators_spfun(self):
        np.testing.assert_allclose(
            full("x=full(speye(2,4));"),
            [[1, 0, 0, 0], [0, 1, 0, 0]])
        np.testing.assert_allclose(
            val("rng(1);S=sprand(sparse(eye(3)));"
                "x=[issparse(S) nnz(S)];"), [[1, 3]])
        np.testing.assert_allclose(
            full("x=full(spfun(@(v) v+1,"
                 "sparse([0 3;4 0])));"),
            [[0, 4], [5, 0]])
        np.testing.assert_allclose(
            val("e=ones(4,1);"
                "x=full(spdiags([e -2*e e],-1:1,4,4));"),
            [[-2, 1, 0, 0], [1, -2, 1, 0],
             [0, 1, -2, 1], [0, 0, 1, -2]])

    def test_arith_solve_factor(self):
        np.testing.assert_allclose(
            val("S=sparse([1 0;0 2]);"
                "x=[issparse(S+S) issparse(S+eye(2)) "
                "issparse(S.*eye(2)) issparse([S eye(2)]) "
                "issparse(S\\sparse([1;1])) "
                "issparse(S\\[1;1])];"),
            [[1, 0, 1, 1, 1, 0]])
        np.testing.assert_allclose(
            val("x=sparse([2 1;1 2])\\[3;3];"), [[1], [1]])
        np.testing.assert_allclose(
            val("[L,U,P]=lu(sparse([2 1;1 2]));"
                "x=full(P*sparse([2 1;1 2])-L*U);"),
            np.zeros((2, 2)), atol=1e-12)
        np.testing.assert_allclose(
            val("R=chol(sparse([4 1;1 3]));x=full(R'*R);"),
            [[4, 1], [1, 3]], atol=1e-12)
        np.testing.assert_allclose(
            val("x=sort(eigs(sparse(diag([5 1 3])),2));"),
            [[3], [5]], atol=1e-9)
        np.testing.assert_allclose(
            val("x=sort(svds(sparse(diag([5 1 3])),2));"),
            [[3], [5]], atol=1e-9)

    def test_spy_spparms(self):
        r = mr.run_source("spy(sparse([1 0;0 2]));x=1;")
        self.assertEqual(list(r.output),
                         [".", " .", "nz = 2"])
        r = mr.run_source("spy([1 0 3],'r*',2);x=1;")
        self.assertEqual(list(r.output), ["* *", "nz = 2"])
        np.testing.assert_allclose(
            val("spparms('default');"
                "x=[spparms('autommd') spparms('piv_tol')];"),
            [[1, 0.1]])
        np.testing.assert_allclose(
            val("spparms('autommd',0);"
                "x=spparms('autommd');spparms('default');"),
            [[0]])
        self.assertEqual(
            val("[k,v]=spparms();x=k{8};"), "autommd")
        for src in ("spy(sparse(eye(2)),'zz');",
                    "spy(sparse(eye(2)),0);",
                    "x=spparms('bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)


class TestCoreDefects238(unittest.TestCase):
    def test_d1_sparse_power(self):
        np.testing.assert_allclose(
            full("x=full(sparse([1 0;0 2])^2);"),
            [[1, 0], [0, 4]])
        self.assertEqual(
            val("x=issparse(sparse([1 0;0 2])^0);")[0, 0], 1)

    def test_d2_nzmax_allocation(self):
        self.assertEqual(val("x=nzmax(spalloc(3,4,5));")[0, 0],
                         5)
        self.assertEqual(
            val("x=nzmax(sparse(1,2,3,4,5,10));")[0, 0], 10)

    def test_d3_logical_sparse_class(self):
        self.assertEqual(val("x=class(sparse(true));"),
                         "logical")
        self.assertEqual(
            val("x=islogical(sparse(logical([1 0;0 1])));")
            [0, 0], 1)

    def test_d4_factor_storage_and_outputs(self):
        np.testing.assert_allclose(
            val("[L,U,P]=lu(sparse([2 1;1 2]));"
                "x=[issparse(L) issparse(U) issparse(P) "
                "issparse(chol(sparse([4 1;1 3]))) "
                "issparse(inv(sparse([2 1;1 2])))];"),
            [[1, 1, 1, 1, 1]])
        np.testing.assert_allclose(
            val("[L,U,P,Q]=lu(sparse([2 1;1 2]));"
                "x=full(P*sparse([2 1;1 2])*Q-L*U);"),
            np.zeros((2, 2)), atol=1e-12)
        self.assertEqual(
            val("[R,p,S]=chol(sparse([4 1;1 3]));x=p;")[0, 0],
            0)

    def test_d5_spdiags(self):
        np.testing.assert_allclose(
            full("x=full(spdiags([1;2;3],1,3,3));"),
            [[0, 2, 0], [0, 0, 3], [0, 0, 0]])
        np.testing.assert_allclose(
            val("[B,d]=spdiags(sparse([1 2 3;0 4 5]));x=B;"),
            [[1, 2, 3], [4, 5, 0]])
        np.testing.assert_allclose(
            val("[B,d]=spdiags(sparse([1 2 3;0 4 5]));"
                "x=size(d);"), [[3, 1]])
        np.testing.assert_allclose(
            val("x=spdiags(sparse([1 2;0 3]),1);"),
            [[0], [2]])
        np.testing.assert_allclose(
            full("x=full(spdiags([7;8;9],0,"
                 "sparse(zeros(3))));"),
            np.diag([7, 8, 9]))

    def test_d6_sprand_rc(self):
        self.assertEqual(
            val("rng(1);x=issparse(sprand(6,6,0.5,0.1));")
            [0, 0], 1)
        self.assertEqual(
            val("rng(1);x=issparse(sprandn(6,6,0.5,0.1));")
            [0, 0], 1)

    def test_d7_unary_storage(self):
        np.testing.assert_allclose(
            val("S=sparse([-1 0;0 2]);"
                "x=[issparse(abs(S)) issparse(sin(S)) "
                "issparse(tril(S)) issparse(fliplr(S)) "
                "issparse(sum(S)) issparse(max(S))];"),
            [[1, 1, 1, 1, 1, 1]])

    def test_d8_binary_sparse_storage(self):
        np.testing.assert_allclose(
            val("S=sparse([1 0;0 2]);"
                "x=[issparse(S./S) issparse(S.^S) "
                "issparse(S==S)];"),
            [[1, 1, 1]])

    def test_d9_sparse_logical_mask(self):
        np.testing.assert_allclose(
            full("S=sparse([1 0;0 2]);x=full(S(S~=0));"),
            [[1], [2]])

    def test_d10_literal_dot_divide(self):
        np.testing.assert_allclose(
            val("x=2./[1 2];"), [[2, 1]])
        np.testing.assert_allclose(
            full("x=full(2./sparse([1 0;0 2]));"),
            [[2, np.inf], [np.inf, 1]])

    def test_d11_qr_sparse(self):
        np.testing.assert_allclose(
            val("[Q,R]=qr(sparse([1 2;3 4;5 6]));"
                "x=full(Q*R);"),
            [[1, 2], [3, 4], [5, 6]], atol=1e-12)


if __name__ == "__main__":
    unittest.main()
