#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 206 guard: optimisation-solver family (fzero, fminbnd,
fminsearch, fsolve, optimset).

Witness: fuzz_206.py, seeded differential fuzz, analytic
values cross-checked against SciPy + documented MathWorks
contract -- 2,010 cases on each of seeds 206206/2718/42,
mismatches 640/623/630 (1,893/6,030).  The ordinary contract
is exact (all four solvers' values, budgets, Jacobians,
output fields, error contract: 0 mismatches on every seed);
every mismatch is a core mr.py defect an ext module cannot
override (the loader raises on a name collision), classified
in ext_fuzz206.py.

TestSolverGreen pins the correct behaviour.
TestCoreDefects206 encodes the correct MATLAB behaviour per
defect class (red until the coordinator applies the patches):
  1. fzero scalar-guess failure -> NaN/NaN, exitflag -3/-4/-6.
  2. fzero output.intervaliterations.
  3. fzero singular point -> exitflag -5.
  4. fminbnd x1 > x2 -> [], [], exitflag -2.
  5. fsolve matrix x0 / matrix F.
  6. fsolve output.stepsize.
  7. solver(problem) struct syntax.
  8. optimset(@solver) and optimset('lsqnonneg').
  9. MaxIter/MaxFunEvals Inf -> EvalError, not a crash.
 10. FunValCheck 'on' tolerates Inf in fzero/fminbnd/
     fminsearch.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src, name="x"):
    return env(src)[name]


class TestSolverGreen(unittest.TestCase):
    def test_values(self):
        e = env("[x,f,fl]=fzero(@(x) x^2-2,1);")
        self.assertAlmostEqual(e["x"][0, 0], math.sqrt(2),
                               places=12)
        self.assertEqual(e["fl"][0, 0], 1)
        e = env("[x,f,fl]=fzero(@sin,[3 4]);")
        self.assertAlmostEqual(e["x"][0, 0], math.pi, places=12)
        e = env("[x,f,fl]=fminbnd(@(x) (x-2)^2,0,5);")
        self.assertAlmostEqual(e["x"][0, 0], 2, places=3)
        self.assertEqual(e["fl"][0, 0], 1)
        e = env("[x,f,fl]=fminbnd(@cos,3,4,"
                "optimset('TolX',1e-12));")
        self.assertAlmostEqual(e["x"][0, 0], math.pi, places=7)
        e = env("[x,f,fl]=fminsearch(@(x) (x(1)-1)^2"
                "+(x(2)+2)^2,[0;0]);")
        self.assertTrue(np.allclose(e["x"], [[1], [-2]],
                                    atol=1e-3))
        self.assertEqual(e["fl"][0, 0], 1)
        e = env("[x,f,fl]=fsolve(@(x) [x(1)^2+x(2)^2-1;"
                "x(1)-x(2)],[1;0]);")
        self.assertTrue(np.allclose(
            e["x"], [[math.sqrt(0.5)]] * 2, atol=1e-5))
        self.assertGreater(e["fl"][0, 0], 0)
        e = env("[x,f,fl,o,j]=fsolve(@(x) [x(1)^2-2;"
                "x(2)^2-3],[1;1]);")
        self.assertTrue(np.allclose(
            e["j"], np.diag([2 * math.sqrt(2),
                             2 * math.sqrt(3)]), atol=1e-3))

    def test_budgets_and_errors(self):
        e = env("[x,f,fl]=fminsearch(@(x) (x-1)^2,0,"
                "optimset('MaxFunEvals',3));")
        self.assertEqual(e["fl"][0, 0], 0)
        e = env("[x,f,fl]=fminbnd(@(x) (x-1)^2,0,4,"
                "optimset('MaxIter',2));")
        self.assertEqual(e["fl"][0, 0], 0)
        with self.assertRaises(mr.EvalError):
            mr.run_source("[x,f,fl]=fzero(@(x) x^2+1,[0 1]);")
        with self.assertRaises(mr.EvalError):
            mr.run_source("[x,f,fl]=fzero(@(x) NaN,1);")
        with self.assertRaises(mr.EvalError):
            mr.run_source("[x,f,fl]=fminsearch(@(x) NaN,0,"
                          "optimset('FunValCheck','on'));")
        with self.assertRaises(mr.EvalError):
            mr.run_source("[x,f,fl]=fsolve(@(x) Inf,0,"
                          "optimset('FunValCheck','on'));")
        with self.assertRaises(mr.EvalError):
            mr.run_source("[x,f,fl]=fminbnd(@(x) (x-1)^2,0,2,"
                          "optimset('MaxIter',2.5));")

    def test_output_fields(self):
        for src in ("[x,f,fl,o]=fminbnd(@(x)(x-1)^2,0,2);",
                    "[x,f,fl,o]=fminsearch(@(x)(x-1)^2,0);",
                    "[x,f,fl,o]=fsolve(@(x) x-1,0);"):
            e = env(src + "a=o.iterations;b=o.funcCount;"
                    "c=o.algorithm;d=o.message;")
            self.assertGreaterEqual(e["a"][0, 0], 0)
            self.assertGreaterEqual(e["b"][0, 0], 1)
            self.assertIsInstance(e["c"], str)
            self.assertIsInstance(e["d"], str)


class TestCoreDefects206(unittest.TestCase):
    def test_1_fzero_fail_returns_nan(self):
        for src, flag in (
                ("[x,f,e]=fzero(@(x) 5,1);", -6),
                ("[x,f,e]=fzero(@(x) x^2+1,0);", -3),
                ("[x,f,e]=fzero(@(x) sqrt(x)+1,1);", -4)):
            e = env(src)
            self.assertTrue(math.isnan(e["x"][0, 0]), src)
            self.assertTrue(math.isnan(e["f"][0, 0]), src)
            self.assertEqual(e["e"][0, 0], flag, src)

    def test_2_fzero_intervaliterations(self):
        e = env("[x,f,fl,o]=fzero(@(x) x-2,[0 4]);"
                "y=o.intervaliterations;")
        self.assertEqual(e["y"][0, 0], 0)
        e = env("[x,f,fl,o]=fzero(@(x) x-2,5);"
                "y=o.intervaliterations;")
        self.assertGreaterEqual(e["y"][0, 0], 1)

    def test_3_fzero_singular(self):
        e = env("[x,f,fl]=fzero(@(x) 1/(x-1),[0 2]);")
        self.assertAlmostEqual(e["x"][0, 0], 1, places=6)
        self.assertEqual(e["fl"][0, 0], -5)
        e = env("[x,f,fl]=fzero(@tan,2);")
        self.assertAlmostEqual(e["x"][0, 0], math.pi / 2,
                               places=6)
        self.assertEqual(e["fl"][0, 0], -5)

    def test_4_fminbnd_reversed(self):
        e = env("[x,f,fl]=fminbnd(@(x) (x-1)^2,2,0);")
        self.assertEqual(e["x"].size, 0)
        self.assertEqual(e["f"].size, 0)
        self.assertEqual(e["fl"][0, 0], -2)

    def test_5_fsolve_matrix(self):
        e = env("[x,f,fl]=fsolve(@(x) x*x*x-[1 2;3 4],ones(2));")
        self.assertEqual(e["x"].shape, (2, 2))
        resid = e["x"] @ e["x"] @ e["x"] \
            - np.array([[1.0, 2.0], [3.0, 4.0]])
        self.assertLess(np.max(np.abs(resid)), 1e-5)
        self.assertEqual(e["f"].shape, (2, 2))
        self.assertGreater(e["fl"][0, 0], 0)
        e = env("[x,f,fl]=fsolve(@(x) x.^2-[2 3;5 6],ones(2));")
        self.assertTrue(np.allclose(
            e["x"], np.sqrt([[2, 3], [5, 6]]), atol=1e-4))

    def test_6_fsolve_stepsize(self):
        e = env("[x,f,fl,o]=fsolve(@(x) x^2-2,1);"
                "y=o.stepsize;")
        self.assertGreaterEqual(e["y"][0, 0], 0)
        self.assertTrue(math.isfinite(e["y"][0, 0]))

    def test_7_problem_struct(self):
        e = env("p.objective=@(x) x-2;p.x0=0;p.solver='fzero';"
                "[x,f,fl]=fzero(p);")
        self.assertAlmostEqual(e["x"][0, 0], 2, places=9)
        e = env("p.objective=@(x) (x-2)^2;p.x1=0;p.x2=5;"
                "p.solver='fminbnd';[x,f,fl]=fminbnd(p);")
        self.assertAlmostEqual(e["x"][0, 0], 2, places=3)
        e = env("p.objective=@(x) (x-2)^2;p.x0=0;"
                "p.solver='fminsearch';[x,f,fl]=fminsearch(p);")
        self.assertAlmostEqual(e["x"][0, 0], 2, places=3)
        e = env("p.objective=@(x) x-2;p.x0=0;p.solver='fsolve';"
                "p.options=optimset('Display','off');"
                "[x,f,fl]=fsolve(p);")
        self.assertAlmostEqual(e["x"][0, 0], 2, places=5)

    def test_8_optimset_handle(self):
        self.assertEqual(
            val("o=optimset(@fminsearch);x=o.TolX;")[0, 0], 1e-4)
        self.assertEqual(
            val("o=optimset(@fminbnd);x=o.TolX;")[0, 0], 1e-4)
        self.assertEqual(
            val("o=optimset(@fzero);x=o.TolX;")[0, 0],
            float(np.finfo(float).eps))
        env("o=optimset('lsqnonneg');")  # must not error
        env("o=optimset(@lsqnonneg);")

    def test_9_budget_inf_is_error_not_crash(self):
        for src in (
                "[x,f,fl]=fminsearch(@(x)(x-1)^2,0,"
                "optimset('MaxIter',Inf));",
                "[x,f,fl]=fminbnd(@(x)(x-1)^2,0,2,"
                "optimset('MaxFunEvals',-Inf));",
                "[x,f,fl]=fsolve(@(x) x-1,0,"
                "optimset('MaxIter',Inf));"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_10_funvalcheck_tolerates_inf(self):
        e = env("[x,f,fl]=fminsearch(@(x) Inf,0,"
                "optimset('FunValCheck','on'));")
        self.assertEqual(e["f"][0, 0], math.inf)
        e = env("[x,f,fl]=fminbnd(@(x) Inf,0,1,"
                "optimset('FunValCheck','on'));")
        self.assertEqual(e["f"][0, 0], math.inf)
        e = env("[x,f,fl]=fzero(@(x) x^2+1,0,"
                "optimset('FunValCheck','on'));")
        self.assertTrue(math.isnan(e["x"][0, 0]))
        self.assertEqual(e["fl"][0, 0], -3)


if __name__ == "__main__":
    unittest.main()
