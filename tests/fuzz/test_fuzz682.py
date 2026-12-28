#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 682 Symbolic Math Toolbox core (Lane 2).

Candidates measured in PHASES-fa.md first: RF, Antenna,
Phased Array, Radar, WLAN, 5G, Vehicle Network, UAV,
Robotics System, Navigation, Sensor Fusion, Medical
Imaging, Bioinformatics, Financial, Econometrics, Risk
Management, Wavelet, Curve Fitting and Global Optimization
are all in PHASES; Symbolic appears zero times and had no
fuzz core, so it was taken (builtins 5342 at lane start;
this file adds exactly 45).  Contracts from the official
MathWorks pages: solve takes an equation or an expression
(expression means == 0); taylor(f,var) is up to fifth order
at 0 with default Order 6 and ExpansionPoint; symsum(f,k,
a,b) sums a series; expand/collect/children/rewrite/
partfrac/horner/numden are the rearrangement tools; coeffs
returns ascending coefficients, opposite the numeric
polynomial convention.  The core is a real expression
parser plus exact Fraction polynomial/rational algebra.
Seeded fuzz (three seeds) against an independent pure-Python
reference for coeffs, subs, degree, symvar, Taylor, symsum,
Laplace, quadratic solve and rational limit.  Twenty-two
undocumented wrong-case names rejected.  Deviations D1-D8
in fuzz682-fa.md; at step 685 the D1/D2/D4/D5/D6/D7
pins were removed (contracts now pass) and D3 stays.
"""
import math
import random
import unittest
from fractions import Fraction

import numpy as np

import mr

NAMES = ("sym syms str2sym symvar expand collect horner "
         "coeffs polynomialDegree numden partfrac subs solve "
         "taylor limit laplace ilaplace ztrans jacobian "
         "hessian symsum symprod vpa digits poly2sym "
         "sym2poly resultant discriminant children rewrite "
         "pretty latex matlabFunction symfun assumptions "
         "assume assumeAlso sympref symType isSymType "
         "piecewise heaviside dirac kroneckerDelta "
         "equationsToMatrix").split()
REJECTED = ("Sym SYMS str2Sym symVar Expand Solve Taylor "
            "Laplace iLaplace Jacobian Hessian symSum VPA "
            "poly2Sym sym2Poly matlabfunction Heaviside "
            "Dirac Piecewise Assume Symfun zTrans").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


# ---- independent pure-Python reference ----
def ref_eval(coeffs, x):
    return sum(c * x ** i for i, c in enumerate(coeffs))


def ref_deriv_coeffs(coeffs, a, order):
    """Taylor coefficients f^(k)(a)/k! for k < order."""
    out = []
    for k in range(order):
        total = Fraction(0)
        for i in range(k, len(coeffs)):
            total += coeffs[i] * math.comb(i, k) * a ** (i - k)
        out.append(total)
    return out


def poly_text(coeffs, var):
    terms = []
    for i, c in enumerate(coeffs):
        if c:
            terms.append(f"({c})*{var}^{i}" if i else f"({c})")
    return " + ".join(terms) or "0"


class TestFuzz682(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 45)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 22)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # coeffs ascending, opposite numeric convention
        e = env("c=coeffs(str2sym('x^3-2*x'),sym('x')); s=c;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, -2, 0, 1])
        # sym2poly descending
        e = env("s=sym2poly(str2sym('x^3-2*x'));")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 0, -2, 0])
        # solve expression means == 0; roots 2 and 3
        e = env("r=solve(str2sym('x^2-5*x+6'),sym('x')); "
                "s=[r{1}.SymValue r{2}.SymValue];")
        self.assertEqual(sorted(get(e).ravel()), [2.0, 3.0])
        # solve system returns struct of solutions
        e = env("S=solve({'x+y==1','x-y==3'},{'x','y'}); "
                "s=[str2double(S.x) str2double(S.y)];")
        np.testing.assert_allclose(get(e).ravel(), [2, -1])
        # taylor log(x) at ExpansionPoint 1 (official example):
        # value at x=1.5 vs truncated reference series
        e = env("T=taylor(str2sym('log(x)'),sym('x'),"
                "'ExpansionPoint',1); "
                "s=subs(T,sym('x'),1.5).SymValue;")
        want = sum(((-1) ** (k + 1)) * 0.5 ** k / k
                   for k in range(1, 6))
        np.testing.assert_allclose(get(e).ravel(), [want],
                                   rtol=1e-12)
        # symsum official shape: sum k^2, k=0..10
        e = env("s=symsum(str2sym('k^2'),sym('k'),0,10)"
                ".SymValue;")
        np.testing.assert_allclose(get(e).ravel(), [385])
        # laplace sin(2t) = 2/(s^2+4); ilaplace back, at t=0.5
        e = env("F=laplace(str2sym('sin(2*t)'),sym('t'),"
                "sym('s')); s=subs(F,sym('s'),3).SymValue;")
        np.testing.assert_allclose(get(e).ravel(), [2 / 13],
                                   rtol=1e-12)
        e = env("f=ilaplace(str2sym('1/(s^2+1)'),sym('s'),"
                "sym('t')); s=subs(f,sym('t'),0.5).SymValue;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [math.sin(0.5)], rtol=1e-9)
        # partfrac numeric identity at x=3
        e = env("p=partfrac(str2sym('1/((x+1)*(x+2))'),"
                "sym('x')); s=subs(p,sym('x'),3).SymValue;")
        np.testing.assert_allclose(get(e).ravel(), [1 / 20],
                                   rtol=1e-12)
        # symvar alphabetical; heaviside(0)=1/2; piecewise
        e = env("v=symvar(str2sym('y+a*x')); "
                "s=[strcmp(v{1},'a') strcmp(v{2},'x') "
                "strcmp(v{3},'y') heaviside(0).SymValue "
                "subs(piecewise('x>0',1,-1),sym('x'),-2)"
                ".SymValue];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 1, 0.5, -1])
        # assumptions: assume replaces, assumeAlso adds
        e = env("assume(sym('xq682doc'),'real'); "
                "assumeAlso(sym('xq682doc'),'positive'); "
                "a=assumptions(sym('xq682doc')); s=numel(a); "
                "assume(sym('xq682doc'),'clear');")
        np.testing.assert_allclose(get(e).ravel(), [2])
        # equationsToMatrix
        e = env("[A,b]=equationsToMatrix("
                "{'x+2*y==3','4*x-y==5'},{'x','y'}); "
                "s=[A(1,2) A(2,1) b(1) b(2)];")
        np.testing.assert_allclose(get(e).ravel(), [2, 4, 3, 5])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (682, 1682, 2682):
            rng = random.Random(seed)
            for _case in range(120):
                deg = rng.randint(1, 5)
                coeffs = [rng.randint(-5, 5)
                          for _ in range(deg + 1)]
                if coeffs[-1] == 0:
                    coeffs[-1] = rng.choice([-3, -1, 2, 4])
                text = poly_text(coeffs, "x")
                x0 = rng.randint(-3, 3)
                a = rng.randint(-2, 2)
                x1 = rng.randint(-3, 3)
                m = rng.randint(0, 12)
                r1, r2 = rng.sample(range(-6, 7), 2)
                e = env(
                    f"p=str2sym('{text}'); "
                    "c=coeffs(p,sym('x')); "
                    f"s=[polynomialDegree(p) "
                    f"subs(p,sym('x'),{x0}).SymValue]; "
                    "v=symvar(p); "
                    f"T=taylor(p,sym('x'),{a},'Order',4); "
                    f"tv=subs(T,sym('x'),{x1}).SymValue; "
                    f"sm=symsum(str2sym('{poly_text(coeffs, 'k')}')"
                    f",sym('k'),0,{m}).SymValue; "
                    f"lf=laplace(str2sym('{poly_text(coeffs, 't')}')"
                    ",sym('t'),sym('s')); "
                    "lv=subs(lf,sym('s'),2).SymValue; "
                    f"rt=solve(str2sym('x^2-({r1 + r2})*x+"
                    f"({r1 * r2})'),sym('x')); "
                    f"lm=limit(str2sym('(({text})-"
                    f"({ref_eval(coeffs, a)}))/(x-({a}))'),"
                    f"sym('x'),{a}).SymValue;")
                cases += 1
                # coeffs ascending vs reference
                got_c = get(e, "c").ravel().tolist()
                elements += deg + 1
                if got_c != [float(c) for c in coeffs]:
                    mismatches += 1
                # degree and subs
                elements += 2
                if get(e).ravel().tolist() != [
                        float(deg),
                        float(ref_eval(coeffs, x0))]:
                    mismatches += 1
                # symvar
                elements += 1
                if e["v"].data != [["x"]]:
                    mismatches += 1
                # Taylor truncated value vs reference
                tc = ref_deriv_coeffs(coeffs, a, 4)
                want_tv = float(sum(
                    tc[k] * (x1 - a) ** k for k in range(4)))
                elements += 1
                if abs(float(get(e, "tv").ravel()[0])
                       - want_tv) > 1e-9:
                    mismatches += 1
                # symsum vs reference
                want_sm = sum(ref_eval(coeffs, k)
                              for k in range(m + 1))
                elements += 1
                if float(get(e, "sm").ravel()[0]) != want_sm:
                    mismatches += 1
                # Laplace at s=2 vs reference
                want_lv = sum(c * math.factorial(i) / 2 ** (i + 1)
                              for i, c in enumerate(coeffs))
                elements += 1
                if abs(float(get(e, "lv").ravel()[0])
                       - want_lv) > 1e-9:
                    mismatches += 1
                # quadratic roots vs constructed roots
                got_roots = sorted(
                    float(row[0].data[0][0]["SymValue"].ravel()[0])
                    for row in e["rt"].data)
                elements += 2
                if got_roots != sorted([float(r1), float(r2)]):
                    mismatches += 1
                # rational limit = derivative at a
                want_lm = float(ref_deriv_coeffs(coeffs, a, 2)[1])
                elements += 1
                if abs(float(get(e, "lm").ravel()[0])
                       - want_lm) > 1e-9:
                    mismatches += 1
        print(f"fuzz682 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D7: D3 pin stays; D1/D2/D4/D5/D6/D7 pins
    # removed at step 685 (ext_compat685.py) because the
    # documented contracts now pass ----
    def test_d1_sym_arithmetic(self):
        e = env("x=sym('x'); y=x+1; s=subs(y,sym('x'),2)"
                ".SymValue;")
        np.testing.assert_allclose(get(e).ravel(), [3])

    def test_d2_symbolic_diff(self):
        e = env("s=diff(str2sym('x^2'),sym('x')).SymExpr;")
        self.assertEqual(e["s"], "2*x")

    @unittest.expectedFailure
    def test_d3_dsolve(self):
        e = env("s=dsolve(str2sym('y'));")
        self.assertIn("s", e)

    def test_d4_matlab_function_handle(self):
        e = env("f=matlabFunction(str2sym('x^2')); s=f(3);")
        np.testing.assert_allclose(get(e).ravel(), [9])

    def test_d5_assumptions_affect_solve(self):
        e = env("assume(sym('xq682d5'),'positive'); "
                "r=solve(str2sym('xq682d5^2-4'),"
                "sym('xq682d5')); s=numel(r); "
                "assume(sym('xq682d5'),'clear');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    def test_d6_vpa_arbitrary_precision(self):
        e = env("s=vpa(sym('pi'),50).SymExpr;")
        self.assertTrue(e["s"].startswith(
            "3.1415926535897932384626433832795028841971693993751"))

    def test_d7_fourier(self):
        e = env("s=fourier(str2sym('exp(-t^2)'));")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
