#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 717 Curve Fitting compatibility (Lane 1).

Addresses D1-D8 of fuzz714-fa.md in ext_compat717.py:
3 documented new names (fnplt, slvblk, rpmak; absence
verified against mr.BUILTINS at total 5662 before
building) and 14 overrides (fnval, fnder, spapi, spap2,
spaps, cscvn, fnbrk, fn2fm, fncmb, fnint, fnzeros,
fnrfn, fnxtr, spcol).  Contracts from official MathWorks
Curve Fitting Toolbox pages: fnval/fnder on all forms,
fnplt curve points, rpmak rational pp with denominator
row per piece, slvblk block solve, gridded cell spapi/
spap2, vector-valued spaps, fnzeros bracket intervals,
fncmb division to rational rB with form preservation,
fnbrk(f) form name, cscvn natural open / periodic
closed, fnxtr extrapolation order.  Labelled guesses:
gridded values orientation, exact slvblk layout, exact
fnzeros bracket width, fnplt default point count, spaps
rho scale (rho=1/lambda here), spap2(l,...) knots from
aptknt on an equally spaced subsequence, fnxtr order
semantics.  Seeded fuzz (three seeds) against SciPy
BSpline/CubicSpline and closed forms.  Remainders pinned
expectedFailure: stform, tpapi, bkbrk, spcrv count,
fnder on rB, fncmb division with dim>1.
"""
import math
import random
import unittest

import numpy as np
from scipy.interpolate import BSpline, CubicSpline

import mr

NEW = "fnplt slvblk rpmak".split()
OVERRIDES = ("fnval fnder spapi spap2 spaps cscvn fnbrk "
             "fn2fm fncmb fnint fnzeros fnrfn fnxtr "
             "spcol").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.size == 0:
        return "[]"
    rows = [" ".join(repr(float(v)) for v in row)
            for row in np.atleast_2d(a)]
    return "[" + ";".join(rows) + "]"


class TestCompat717(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 3)
        self.assertEqual(len(OVERRIDES), 14)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW + OVERRIDES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_fnval_fnder_bform_and_tensor(self):
        e = env("o=spmak([0 0 1 1],[0 1]); s=fnval(o,0.5);")
        np.testing.assert_allclose(get(e).ravel(), [0.5])
        e = env("o=fnder(spmak([0 0 0 1 1 1],[0 1 0])); "
                "s=[o.order fnval(o,[0 0.5 1])];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 2, 0, -2], atol=1e-12)
        # gridded tensor interpolation, bilinear closed form
        e = env("o=spapi({2,2},{[0 1],[0 2]},[0 1;2 3]); "
                "s=fnval(o,{[0 0.5 1],[0 1 2]});")
        np.testing.assert_allclose(
            get(e), [[0, 0.5, 1], [1, 1.5, 2], [2, 2.5, 3]],
            atol=1e-12)
        e = env("o=spap2({[0 0 1 1],[0 0 1 1]},[2 2],"
                "{[0 0.5 1],[0 0.5 1]},"
                "[0 0.5 1;0.5 1 1.5;1 1.5 2]); "
                "s=fnval(o,{0.25,0.75});")
        np.testing.assert_allclose(get(e).ravel(), [1.0],
                                   atol=1e-10)

    def test_d2_minimal_pp_to_b(self):
        e = env("o=fn2fm(csapi([0 1 2],[0 1 0]),'B-'); "
                "s=[o.number o.knots];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [5, 0, 0, 0, 0, 1, 2, 2, 2, 2], atol=1e-12)
        # discontinuous pp keeps full multiplicity
        e = env("o=fn2fm(ppmak([0 1 2],[0 0;0 1]),'B-'); "
                "s=o.number;")
        np.testing.assert_allclose(get(e).ravel(), [4])
        # fnrfn / fnint on B- stay B- and exact
        e = env("o=fnrfn(spmak([0 0 0 0 2 2 2 2],"
                "[0 1 2 3]),1); s=[o.number fnval(o,1)];")
        np.testing.assert_allclose(get(e).ravel(), [5, 1.5],
                                   atol=1e-10)
        e = env("o=fnint(spmak([0 0 1 1],[0 1]),0.7); "
                "s=[o.order fnval(o,[0 1])];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [3, 0.7, 1.2], atol=1e-12)

    def test_d3_spaps_vector_and_spap2_pieces(self):
        e = env("[o,vals,rho]=spaps([0 1 2 3 4],"
                "[0 1 0 1 0;1 0 1 0 1],0.5); "
                "s=[o.dim sum(sum(([0 1 0 1 0;1 0 1 0 1]"
                "-vals).^2)) rho>0];")
        np.testing.assert_allclose(get(e).ravel(), [2, 0.5, 1],
                                   atol=1e-8)
        e = env("o=spap2(2,4,0:0.5:4,sin(0:0.5:4)); "
                "s=[o.number length(unique(o.knots))-1];")
        np.testing.assert_allclose(get(e).ravel(), [5, 2])

    def test_d4_fnzeros_bracket_fnxtr_order(self):
        e = env("z=fnzeros(ppmak([0 2],[1 -1])); "
                "s=[z(1) z(2) z(2)-z(1)];")
        v = get(e).ravel()
        self.assertLess(v[0], 1.0)
        self.assertGreater(v[1], 1.0)
        self.assertGreater(v[2], 0)
        # order 1: constant extrapolation; order 2: tangent
        e = env("o=fnxtr(ppmak([0 1],[1 0]),[-1 2],1); "
                "s=[fnval(o,-1) fnval(o,2)];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1])
        e = env("o=fnxtr(ppmak([0 1],[1 0]),[-1 2],2); "
                "s=[fnval(o,-1) fnval(o,2)];")
        np.testing.assert_allclose(get(e).ravel(), [-1, 2])

    def test_d5_fncmb_division_form_dim(self):
        e = env("o=fncmb(csapi([0 1 2],[1 2 1]),'/',"
                "csapi([0 1 2],[1 1 1])); "
                "s=[fnval(o,[0 1 2])];")
        np.testing.assert_allclose(get(e).ravel(), [1, 2, 1],
                                   atol=1e-10)
        self.assertEqual(
            env("o=fncmb(csapi([0 1],[1 2]),'/',"
                "csapi([0 1],[1 1])); s=o.form;")["s"], "rB")
        self.assertEqual(
            env("o=fncmb(spmak([0 0 1 1],[0 1]),'+',"
                "spmak([0 0 1 1],[1 1])); s=o.form;")["s"],
            "B-")
        e = env("o=fncmb(csapi([0 1],[0 1;1 0]),'*',"
                "csapi([0 1],[1 1;0 1])); s=fnval(o,0.5);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.5, 0.25], atol=1e-12)

    def test_d6_spcol_slvblk(self):
        e = env("A=spcol([0 0 0 0 1 2 2 2 2],4,"
                "[0 0.5 1 1.5 2],'slvblk'); "
                "B=spcol([0 0 0 0 1 2 2 2 2],4,"
                "[0 0.5 1 1.5 2]); s=sum(sum(abs(A-B)));")
        self.assertGreater(get(e).ravel()[0], 0)
        e = env("s=slvblk(spcol([0 0 1 1],2,"
                "[0.25;0.75],'slvblk'),[0.25;0.75]);")
        np.testing.assert_allclose(get(e).ravel(), [0, 1],
                                   atol=1e-12)

    def test_d7_cscvn_natural_periodic(self):
        # natural: second derivative zero at both ends
        e = env("o=cscvn([0 1 2;0 1 0]); d=fnder(o,2); "
                "t=fnbrk(o,'interv'); "
                "s=fnval(d,[t(1) t(2)]);")
        np.testing.assert_allclose(get(e), np.zeros((2, 2)),
                                   atol=1e-10)
        # closed: periodic, interpolates the points
        e = env("o=cscvn([0 1 1 0 0;0 0 1 1 0]); "
                "s=fnval(o,0);")
        np.testing.assert_allclose(get(e).ravel(), [0, 0],
                                   atol=1e-12)

    def test_d8_fnbrk_form_and_parts(self):
        self.assertEqual(
            env("s=fnbrk(spmak([0 0 1 1],[0 1]));")["s"],
            "B-")
        self.assertEqual(
            env("s=fnbrk(csapi([0 1],[0 1]));")["s"], "pp")
        e = env("[a,b,c]=fnbrk(spmak([0 0 1 1],[0 1])); "
                "s=c;")
        np.testing.assert_allclose(get(e).ravel(), [2])

    def test_new_names_closed_forms(self):
        e = env("o=fnplt(csapi([0 1 2],[0 1 0]),[0 2]); "
                "s=[size(o,1) size(o,2) o(2,51)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 101, 1], atol=1e-10)
        e = env("o=rpmak([0 1],[1 0;1 1]); "
                "s=fnval(o,[0 0.5 1]);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1 / 3, 0.5], atol=1e-12)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (717, 1717, 2717):
            rng = random.Random(seed)
            for _case in range(80):
                n = rng.randint(5, 8)
                x = np.sort(np.array(
                    [0.0] + [rng.uniform(0.2, 2.8)
                             for _ in range(n - 2)] + [3.0]))
                y = np.array([rng.uniform(-2, 2)
                              for _ in range(n)])
                q = np.linspace(0.1, 2.9, 7)
                cs = CubicSpline(x, y, bc_type="not-a-knot")
                want_b = cs(q)
                coefs_m = np.array(
                    [rng.uniform(-2, 2) for _ in range(6)])
                knots_m = np.array(
                    [0, 0, 0, 0, 1, 2, 3, 3, 3, 3], float)
                bs = BSpline(knots_m, coefs_m, 3)
                want_val = bs(q)
                want_der = bs.derivative(1)(q)
                anti = bs.antiderivative()
                want_int = anti(q) - anti(0.0) + 0.3
                want_div = cs(q) / (cs(q) + 5.0)
                # tensor bilinear reference
                z = np.array([[rng.uniform(-1, 1)
                               for _ in range(3)]
                              for _ in range(3)])
                gx = np.array([0.0, 0.5, 1.0])
                gy = np.array([0.0, 1.0, 2.0])
                # bilinear interp at grid of qx,qy
                qx = np.array([0.25, 0.75])
                qy = np.array([0.5, 1.5])
                want_t = np.zeros((2, 2))
                for i, xv in enumerate(qx):
                    for j, yv in enumerate(qy):
                        # z[i,j] at (gx[i],gy[j])
                        fx = xv / 0.5
                        fy = yv / 1.0
                        i0 = min(int(fx), 1)
                        j0 = min(int(fy), 1)
                        tx, ty = fx - i0, fy - j0
                        want_t[i, j] = (
                            z[i0, j0] * (1 - tx) * (1 - ty)
                            + z[i0 + 1, j0] * tx * (1 - ty)
                            + z[i0, j0 + 1] * (1 - tx) * ty
                            + z[i0 + 1, j0 + 1] * tx * ty)
                # slvblk reference: dense collocation solve
                knots_c = np.array(
                    [0, 0, 0, 0, 1, 2, 2, 2, 2], float)
                tau = np.array([0.0, 0.5, 1.0, 1.5, 2.0])
                A = BSpline.design_matrix(
                    tau, knots_c, 3).toarray()
                rhs = np.array([rng.uniform(-1, 1)
                                for _ in range(5)])
                want_solve = np.linalg.solve(A, rhs)
                a_q = rng.uniform(0.5, 2)
                b_q = rng.uniform(0.5, 2.5)
                c_q = np.array([a_q, -2 * a_q * b_q,
                                a_q * b_q * b_q - 1])
                roots = sorted(
                    r for r in (b_q - 1 / math.sqrt(a_q),
                                b_q + 1 / math.sqrt(a_q))
                    if 0 <= r <= 3)
                src = (
                    f"x={lit(x)}; y={lit(y)}; q={lit(q)}; "
                    "o1=fn2fm(csapi(x,y),'B-'); "
                    f"o2=spmak({lit(knots_m)},{lit(coefs_m)}); "
                    "d2=fnder(o2); i2=fnint(o2,0.3); "
                    "o3=fncmb(csapi(x,y),'/',"
                    "fncmb(csapi(x,y),'+',5)); "
                    f"o4=spapi({{2,2}},{{[0 0.5 1],[0 1 2]}},"
                    f"{lit(z)}); "
                    f"sol=slvblk(spcol({lit(knots_c)},4,"
                    f"{lit(tau)},'slvblk'),{lit(rhs.reshape(-1,1))}); "
                    f"quad=ppmak([0 3],{lit(c_q)}); "
                    "zq=fnzeros(quad); "
                    "s=[fnval(o1,q) fnval(o2,q) fnval(d2,q) "
                    "fnval(i2,q) fnval(o3,q) "
                    "reshape(fnval(o4,{[0.25 0.75],"
                    "[0.5 1.5]}),1,[]) "
                    "reshape(sol,1,[]) "
                    "reshape((zq(1,:)+zq(2,:))/2,1,[]) "
                    "reshape(zq(2,:)-zq(1,:),1,[])];")
                e = env(src)
                got = get(e).ravel()
                want = np.concatenate([
                    want_b, want_val, want_der, want_int,
                    want_div, want_t.ravel(order="F"),
                    want_solve, np.array(roots),
                    np.full(len(roots), 8e-8)])
                cases += 1
                elements += len(want)
                ok = got.size == want.size and np.allclose(
                    got, want, rtol=1e-6, atol=2e-6)
                if not ok:
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, _case,
                              got.size, want.size,
                              np.max(np.abs(got - want))
                              if got.size == want.size else "")
        print(f"compat717 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 200)

    # ---- remainders (documented ideal, currently failing) ----
    @unittest.expectedFailure
    def test_r_stform(self):
        e = env("o=fn2fm(csapi([0 1],[0 1]),'st'); "
                "s=o.form;")
        self.assertEqual(e["s"], "st")

    @unittest.expectedFailure
    def test_r_tpapi_present(self):
        self.assertIn("tpapi", mr.BUILTINS)

    @unittest.expectedFailure
    def test_r_bkbrk_present(self):
        self.assertIn("bkbrk", mr.BUILTINS)

    @unittest.expectedFailure
    def test_r_spcrv_subdivision_count(self):
        e = env("o=spcrv([0 1 2 3;0 1 0 1],3); "
                "s=size(o,2);")
        self.assertNotEqual(get(e).ravel()[0], 20)

    @unittest.expectedFailure
    def test_r_fnder_rational(self):
        e = env("o=fncmb(csapi([0 1],[1 2]),'/',"
                "csapi([0 1],[1 1])); d=fnder(o); "
                "s=fnval(d,0.5);")
        np.testing.assert_allclose(get(e).ravel(), [0.5])

    @unittest.expectedFailure
    def test_r_fncmb_division_dim2(self):
        e = env("o=fncmb(csapi([0 1],[1 2;2 1]),'/',"
                "csapi([0 1],[1 1;1 1])); s=fnval(o,0.5);")
        np.testing.assert_allclose(get(e).ravel(), [1.5, 1.5])


if __name__ == "__main__":
    unittest.main()
