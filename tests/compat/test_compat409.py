import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 409 sparse iterative-solver defects D1-D10
(fuzz406).

fuzz406_sparse.py: 419/43495 mismatched before, 12/43495 after
ext_compat409.  The 12 are exactly the eigs/svds k >= n
invalid cases (2 + 2 per seed x 3 seeds): MathWorks documents
k larger than size(A,2) clamping to size(A,2) for eigs and k
larger than min(size(A)) replaced by the maximum meaningful k
for svds (pages read 2026-12-25), so those fuzz claims are
rejected and pinned here as documented behaviour, not as
expectedFailure.  No new builtin names (3101 before and
after); pcg/gmres/bicgstab/minres/symmlq real-double forms
delegate to the originals after strict validation.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestD1BreakdownRestart409(unittest.TestCase):
    def test_small_2x2_all_four(self):
        for name in ("bicg", "cgs", "qmr", "tfqmr"):
            e = env(f"[x,flag,relres,iter,resvec]="
                    f"{name}([4 2;1 3],[1;1],1e-12,100);")
            np.testing.assert_allclose(e["x"], [[0.1], [0.3]],
                                       atol=1e-9, err_msg=name)
            self.assertEqual(e["flag"][0, 0], 0, name)
            self.assertEqual(len(e["resvec"]),
                             int(e["iter"][0, 0]) + 1, name)


class TestD2AfunTransp409(unittest.TestCase):
    def test_transp_flag_all_four(self):
        for name in ("bicg", "cgs", "qmr", "tfqmr"):
            e = env("A=[4 2;1 3];[x,flag]=" + name +
                    "(@(v,t) (strcmp(t,'transp')*A'+"
                    "strcmp(t,'notransp')*A)*v,[1;1],1e-12,100);")
            np.testing.assert_allclose(e["x"], [[0.1], [0.3]],
                                       atol=1e-9, err_msg=name)
            self.assertEqual(e["flag"][0, 0], 0, name)

    def test_one_arg_handle_still_works(self):
        e = env("[x,flag]=bicg(@(v) [3*v(1)+2*v(2);"
                "v(1)-v(2)],[2;4],1e-12,10,[],[],[2;-2]);")
        self.assertEqual(e["flag"][0, 0], 0)
        np.testing.assert_allclose(e["x"], [[2], [-2]],
                                   atol=1e-12)


class TestD3D4ComplexSingle409(unittest.TestCase):
    def test_complex_pcg_catalogue_case(self):
        e = env("[x,flag]=pcg([4+1i 1;1 3],[1;1],1e-12,100);")
        ref = np.linalg.solve(np.array([[4 + 1j, 1], [1, 3]]),
                              np.array([1.0, 1.0]))
        np.testing.assert_allclose(e["x"].ravel(), ref, atol=1e-9)
        self.assertEqual(e["flag"][0, 0], 0)

    def test_complex_hermitian_pcg_gmres_bicgstab(self):
        rng = np.random.default_rng(409)
        n = 6
        M = rng.standard_normal((n, n)) \
            + 1j * rng.standard_normal((n, n))
        A = M @ M.conj().T + n * np.eye(n)
        b = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        ref = np.linalg.solve(A, b)

        def lit(Mx):
            rows = []
            for row in np.atleast_2d(Mx):
                rows.append(" ".join(
                    f"({v.real:.17g}+{v.imag:.17g}i)"
                    for v in row))
            return "[" + ";".join(rows) + "]"

        for name, extra in (("pcg", ""), ("gmres", "[],"),
                            ("bicgstab", "")):
            e = env(f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                    f"[x,flag]={name}(A,b,{extra}1e-12,500);")
            np.testing.assert_allclose(e["x"].ravel(), ref,
                                       atol=1e-8, err_msg=name)
            self.assertEqual(e["flag"][0, 0], 0, name)

    def test_single_class(self):
        x = val("x=pcg(single([4 1;1 3]),single([1;1]));")
        self.assertEqual(x.dtype, np.float32)
        np.testing.assert_allclose(x, [[2 / 11], [3 / 11]],
                                   atol=1e-6)
        x = val("x=bicg(single([4 2;1 3]),single([1;1]),"
                "1e-6,100);")
        self.assertEqual(x.dtype, np.float32)


class TestD5Lsqr409(unittest.TestCase):
    def test_lsvec_sixth_output(self):
        e = env("[x,flag,relres,iter,resvec,lsvec]="
                "lsqr([1 0;0 1;1 1],[1;2;3],1e-12,100);")
        np.testing.assert_allclose(e["x"], [[1], [2]], atol=1e-9)
        self.assertEqual(e["flag"][0, 0], 0)
        self.assertEqual(len(e["lsvec"]), len(e["resvec"]))
        self.assertLess(abs(e["lsvec"].ravel()[-1]), 1e-8)

    def test_damp_rejected(self):
        with self.assertRaises(mr.EvalError):
            env("[x,f]=lsqr(eye(2),[1;2],1e-6,10,[],[],"
                "[0;0],0.1);")

    def test_lsqr_vs_lstsq(self):
        rng = np.random.default_rng(7)
        A = rng.standard_normal((20, 8))
        b = rng.standard_normal(20)
        lit = lambda Mx: "[" + ";".join(
            " ".join(f"{v:.17g}" for v in row)
            for row in np.atleast_2d(Mx)) + "]"
        e = env(f"A={lit(A)};b={lit(b.reshape(-1,1))};"
                "[x,flag]=lsqr(A,b,1e-12,200);")
        want = np.linalg.lstsq(A, b, rcond=None)[0]
        np.testing.assert_allclose(e["x"].ravel(), want,
                                   atol=1e-8)
        self.assertEqual(e["flag"][0, 0], 0)


class TestD6Eigs409(unittest.TestCase):
    def test_bothendsreal_smallestnz(self):
        d = val("x=eigs(diag([-5 -4 1 2 3 6]),2,"
                "'bothendsreal');")
        self.assertEqual(sorted(d.ravel()), [-5.0, 6.0])
        d = val("x=eigs(diag([0 0 3 2 1 7]),2,'smallestnz');")
        self.assertEqual(sorted(d.ravel()), [1.0, 2.0])
        d = val("x=eigs(diag([-5 -4 1 2 3 6]),3,"
                "'bothendsreal');")
        self.assertEqual(sorted(d.ravel()), [-5.0, 3.0, 6.0])

    def test_bothends_rejected_be_kept(self):
        with self.assertRaises(mr.EvalError):
            env("d=eigs(diag([-5 -4 1 2 3 6]),2,'bothends');")
        d = val("x=eigs(diag([-5 -4 1 2 3 6]),2,'be');")
        self.assertEqual(sorted(d.ravel()), [-5.0, 6.0])

    def test_k_clamp_documented_rejected_claim(self):
        # MathWorks: k > size(A,2) clamps to size(A,2)
        d = val("x=eigs([4 1;1 3],3);")
        self.assertEqual(d.shape, (2, 1))
        d = val("x=eigs([4 1;1 3],2);")
        self.assertEqual(d.shape, (2, 1))


class TestD7Svds409(unittest.TestCase):
    def test_afun_forms(self):
        e = env("[U,S,V]=svds(@(v,t) "
                "(strcmp(t,'transp')*diag([5 4 3])'+"
                "strcmp(t,'notransp')*diag([5 4 3]))*v,"
                "[3 3],1);")
        self.assertAlmostEqual(e["S"][0, 0], 5.0, places=8)
        e = env("[U,S,V]=svds(@(v,t) "
                "(strcmp(t,'transp')*diag([5 4 3])'+"
                "strcmp(t,'notransp')*diag([5 4 3]))*v,3,3,1);")
        self.assertAlmostEqual(e["S"][0, 0], 5.0, places=8)

    def test_positional_tol_rejected(self):
        with self.assertRaises(mr.EvalError):
            env("s=svds(diag([5 4 3]),1,'largest',1e-10);")

    def test_k_clamp_documented_rejected_claim(self):
        s = val("x=svds([3 0;0 2],3);")
        self.assertEqual(s.shape, (2, 1))
        np.testing.assert_allclose(sorted(s.ravel()), [2, 3])


class TestD8Ilu409(unittest.TestCase):
    def test_three_outputs_ilutp(self):
        e = env("[L,U,P]=ilu(sparse([4 2;1 3]),"
                "struct('type','ilutp','droptol',1e-3));"
                "x=full(P);y=full(L*U);s1=issparse(L);"
                "s2=issparse(U);s3=issparse(P);")
        np.testing.assert_array_equal(e["x"], np.eye(2))
        np.testing.assert_allclose(e["y"], [[4, 2], [1, 3]],
                                   atol=1e-10)
        self.assertTrue(bool(e["s1"][0, 0]))
        self.assertTrue(bool(e["s2"][0, 0]))
        self.assertTrue(bool(e["s3"][0, 0]))

    def test_nofill_and_single_output(self):
        e = env("A=sparse([4 1 0;1 4 1;0 1 4]);"
                "[L,U]=ilu(A);x=full(L*U);W=ilu(A);"
                "w=full(W);")
        np.testing.assert_allclose(
            e["x"], [[4, 1, 0], [1, 4, 1], [0, 1, 4]],
            atol=1e-12)
        # W = L + U - I: diagonal is diag(U)
        self.assertAlmostEqual(e["w"][1, 1], 3.75, places=12)

    def test_crout_droptol(self):
        e = env("A=sparse([4 1 0;1 4 1;0 1 4]);"
                "[L,U,P]=ilu(A,struct('type','crout',"
                "'droptol',1e-6));x=full(L*U);")
        np.testing.assert_allclose(
            e["x"], [[4, 1, 0], [1, 4, 1], [0, 1, 4]],
            atol=1e-8)


class TestD9Invalid409(unittest.TestCase):
    def test_invalid_inputs(self):
        for src in ("[x,f]=pcg([4 1;1 3],[1;1],NaN);",
                    "[x,f]=pcg([4 1;1 3],[1;1],1e-6,0);",
                    "[x,f]=pcg([4 1;1 3],[1;1],1e-6,2.5);",
                    "[x,f]=gmres([4 1;1 3],[1;1],2.5);",
                    "[x,f]=gmres([4 1;1 3],[1;1],0);",
                    "[x,f]=minres([4 1;1 3],[1;1],NaN);",
                    "[x,f]=symmlq([4 1;1 3],[1;1],1e-6,0);",
                    "[x,f]=bicgstab([4 1;1 3],[1;1],1e-6,-3);",
                    "[x,f]=cgs([4 1;1 3],[1;1],0);",
                    "x=ichol([4 1;1 3]);",
                    "[L,U]=ilu([4 2;1 3]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_ichol_sparse_returns_sparse(self):
        e = env("L=ichol(sparse([4 1 0;1 4 1;0 1 4]));"
                "x=full(L*L');s=issparse(L);")
        np.testing.assert_allclose(
            e["x"], [[4, 1, 0], [1, 4, 1], [0, 1, 4]],
            atol=1e-12)
        self.assertTrue(bool(e["s"][0, 0]))


class TestD10Numgrid409(unittest.TestCase):
    def test_L_matches_mathworks_example(self):
        # MathWorks finite-difference example: numgrid('L',10)
        g = val("x=numgrid('L',10);")
        want = np.array([
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 1, 5, 9, 13, 17, 25, 33, 41, 0],
            [0, 2, 6, 10, 14, 18, 26, 34, 42, 0],
            [0, 3, 7, 11, 15, 19, 27, 35, 43, 0],
            [0, 4, 8, 12, 16, 20, 28, 36, 44, 0],
            [0, 0, 0, 0, 0, 21, 29, 37, 45, 0],
            [0, 0, 0, 0, 0, 22, 30, 38, 46, 0],
            [0, 0, 0, 0, 0, 23, 31, 39, 47, 0],
            [0, 0, 0, 0, 0, 24, 32, 40, 48, 0],
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]], dtype=float)
        np.testing.assert_array_equal(g, want)

    def test_all_regions_numbered(self):
        for region in "LCBHANDS":
            e = env(f"G=numgrid('{region}',12);D=delsq(G);"
                    "x=size(D);m=max(G(:));")
            self.assertGreater(e["x"][0, 0], 0, region)
            self.assertEqual(e["x"][0, 0], e["x"][0, 1], region)
            self.assertEqual(e["x"][0, 0], e["m"][0, 0], region)

    def test_N_is_permutation_of_S(self):
        gs = val("x=numgrid('S',12);")
        gn = val("x=numgrid('N',12);")
        self.assertEqual(sorted(gn.ravel()),
                         sorted(gs.ravel()))
        self.assertFalse(np.array_equal(gs, gn))


if __name__ == "__main__":
    unittest.main()
