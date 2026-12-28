import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 406 sparse iterative solvers / eigensolvers fuzz
(first pass).

fuzz406_sparse.py: 756 cases, 43,495 elements, three seeds
(406406, 2718, 42) vs scipy.sparse.linalg, NumPy direct solves
and the documented MathWorks contract; 35,454 mismatched before,
419 after adding the three missing documented names (delsq,
numgrid, dissect; builtins +3 from this lane).  pcg, gmres,
bicgstab, minres and symmlq sections are clean, restarted-gmres
iteration counts match SciPy exactly.  Catalogue D1-D10 closed step 409 (ext_compat409); the k>=n
error claim was rejected against MathWorks docs (k clamps).
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestNewNames406(unittest.TestCase):
    def test_exist_all(self):
        e = env("a=exist('delsq');b=exist('numgrid');"
                "c=exist('dissect');")
        self.assertEqual([e[k][0, 0] for k in "abc"], [5, 5, 5])

    def test_numgrid_square(self):
        np.testing.assert_array_equal(
            val("x=numgrid('S',5);"),
            [[0, 0, 0, 0, 0],
             [0, 1, 4, 7, 0],
             [0, 2, 5, 8, 0],
             [0, 3, 6, 9, 0],
             [0, 0, 0, 0, 0]])

    def test_delsq(self):
        e = env("D=delsq(numgrid('S',4));x=full(D);s=issparse(D);")
        np.testing.assert_array_equal(
            e["x"],
            [[4, -1, -1, 0],
             [-1, 4, 0, -1],
             [-1, 0, 4, -1],
             [0, -1, -1, 4]])
        self.assertTrue(bool(e["s"][0, 0]))
        # smallest eigenvalue of the 10x10-grid Laplacian
        d = val("x=eigs(delsq(numgrid('S',12)),1,'smallestabs');")
        self.assertAlmostEqual(
            d[0, 0], 4 - 4 * np.cos(np.pi / 11), places=8)

    def test_dissect_permutation(self):
        p = val("x=dissect(delsq(numgrid('S',10)));")
        self.assertEqual(sorted(p.ravel().astype(int)),
                         list(range(1, 65)))

    def test_invalid_new(self):
        for src in ("x=numgrid('S',1);", "x=numgrid('S',2.5);",
                    "x=numgrid('Z',8);", "x=delsq([0 -1;2 0]);",
                    "x=delsq('ab');", "p=dissect([1 2 3;4 5 6]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_solver_spot_clean(self):
        e = env("[x,flag]=pcg([4 1;1 3],[1;1],1e-12,100);")
        np.testing.assert_allclose(e["x"], [[2 / 11], [3 / 11]],
                                   atol=1e-10)
        self.assertEqual(e["flag"][0, 0], 0)
        e = env("[x,flag,relres,iter]=gmres([4 2;1 3],[1;1],"
                "2,1e-12,100);")
        np.testing.assert_allclose(e["x"], [[0.1], [0.3]],
                                   atol=1e-10)
        self.assertEqual(e["iter"].shape, (1, 2))


class TestDefects406(unittest.TestCase):
    def test_d1_bicg_family_small_breakdown(self):
        for name in ("bicg", "cgs", "qmr", "tfqmr"):
            e = env(f"[x,flag]={name}([4 2;1 3],[1;1],1e-12,100);")
            np.testing.assert_allclose(e["x"], [[0.1], [0.3]],
                                       atol=1e-9)
            self.assertEqual(e["flag"][0, 0], 0, name)

    def test_d2_afun_transp_flag(self):
        e = env("A=[4 2;1 3];[x,flag]=bicg("
                "@(v,t) (strcmp(t,'transp')*A'+"
                "strcmp(t,'notransp')*A)*v,[1;1],1e-12,100);")
        np.testing.assert_allclose(e["x"], [[0.1], [0.3]],
                                   atol=1e-9)
        self.assertEqual(e["flag"][0, 0], 0)

    def test_d3_complex(self):
        e = env("[x,flag]=pcg([4+1i 1;1 3],[1;1],1e-12,100);")
        ref = np.linalg.solve(np.array([[4 + 1j, 1], [1, 3]]),
                              np.array([1.0, 1.0]))
        np.testing.assert_allclose(e["x"].ravel(), ref, atol=1e-9)
        self.assertEqual(e["flag"][0, 0], 0)

    def test_d4_single_class(self):
        x = val("x=pcg(single([4 1;1 3]),single([1;1]));")
        self.assertEqual(x.dtype, np.float32)

    def test_d5_lsqr_lsvec_and_damp(self):
        e = env("[x,flag,relres,iter,resvec,lsvec]="
                "lsqr([1 0;0 1;1 1],[1;2;3],1e-12,100);")
        self.assertLess(abs(e["lsvec"].ravel()[-1]), 1e-8)
        with self.assertRaises(mr.EvalError):
            env("[x,f]=lsqr(eye(2),[1;2],1e-6,10,[],[],[0;0],0.1);")

    def test_d6_eigs_sigma_and_k(self):
        d = val("x=eigs(diag([-5 -4 1 2 3 6]),2,'bothendsreal');")
        self.assertEqual(sorted(d.ravel()), [-5.0, 6.0])
        d = val("x=eigs(diag([0 0 3 2 1 7]),2,'smallestnz');")
        self.assertEqual(sorted(d.ravel()), [1.0, 2.0])
        # Step 409: k>size(A,2) clamps to size(A,2) per MathWorks
        # docs (rejected catalogue claim), it is not an error.
        d = val("x=eigs([4 1;1 3],3);")
        self.assertEqual(d.size, 2)

    def test_d7_svds_afun_k_tol(self):
        e = env("[U,S,V]=svds(@(v,t) "
                "(strcmp(t,'transp')*diag([5 4 3])'+"
                "strcmp(t,'notransp')*diag([5 4 3]))*v,3,3,1);")
        self.assertAlmostEqual(e["S"][0, 0], 5.0, places=8)
        # Step 409: k>=min(size(A)) clamps per MathWorks docs.
        d = val("x=svds([3 0;0 2],2);")
        self.assertEqual(sorted(d.ravel()), [2.0, 3.0])
        with self.assertRaises(mr.EvalError):
            env("s=svds(diag([5 4 3]),1,'largest',1e-10);")

    def test_d8_ilu_three_outputs(self):
        e = env("[L,U,P]=ilu(sparse([4 2;1 3]),"
                "struct('type','ilutp','droptol',1e-3));x=full(P);")
        self.assertEqual(sorted(e["x"].sum(axis=0)), [1.0, 1.0])

    def test_d9_invalid_accepted(self):
        for src in ("[x,f]=pcg([4 1;1 3],[1;1],NaN);",
                    "[x,f]=pcg([4 1;1 3],[1;1],1e-6,0);",
                    "[x,f]=pcg([4 1;1 3],[1;1],1e-6,2.5);",
                    "[x,f]=gmres([4 1;1 3],[1;1],2.5);",
                    "x=ichol([4 1;1 3]);",
                    "[L,U]=ilu([4 2;1 3]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d10_numgrid_regions(self):
        for region in "LCBHAND":
            e = env(f"G=numgrid('{region}',12);D=delsq(G);"
                    "x=size(D);")
            self.assertGreater(e["x"][0, 0], 0, region)
            self.assertEqual(e["x"][0, 0], e["x"][0, 1], region)


if __name__ == "__main__":
    unittest.main()
