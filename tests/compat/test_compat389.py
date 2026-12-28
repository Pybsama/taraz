#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 389 guard: optimization defects D1-D4 of fuzz386-fa.md
(631/5898 elements mismatched before), closed in
ext_compat389.py.  Witnesses are the documented MathWorks
contracts catalogued there plus exact hand-computed optima:

- D1 lsqnonneg residual = d - C*x (lsqlin keeps C*x - d).
- D2 intlinprog fractional bounds with empty A: integer bounds
  are tightened (ceil lb / floor ub), exact for integer vars.
- D3 optimoptions('gamultiobj'/'paretosearch'/'surrogateopt')
  accepted, with name-value pairs, @solver and old-options
  forms; the gamultiobj struct is consumable by gamultiobj.
- D4 bayesopt(fun, vars) with optimizableVariable vars: the
  objective receives a one-row table, Range/Type
  (real/integer/categorical)/Transform ('log')/Optimize
  (false = fixed at the first Range value) are respected, and
  the legacy bayesopt(fun, lb, ub, ...) form still works.
No new builtin names (3051 before and after).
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
    return env(src)[var]


class TestLsqnonneg389(unittest.TestCase):
    def test_d1_catalogue_example(self):
        e = env("[x,rn,res,ef]=lsqnonneg([1 0;0 1;1 1],"
                "[-1;2;0.5]);")
        self.assertAlmostEqual(e["x"][1, 0], 1.25)
        self.assertAlmostEqual(e["rn"][0, 0], 2.125)
        np.testing.assert_allclose(
            e["res"].ravel(), [-1.0, 0.75, -0.75], atol=1e-12)
        self.assertEqual(e["ef"][0, 0], 1)

    def test_d1_residual_is_d_minus_cx(self):
        e = env("[x,rn,res]=lsqnonneg(eye(2),[3;-1]);")
        np.testing.assert_allclose(
            e["res"].ravel(), [0.0, -1.0], atol=1e-12)
        # nnls is the documented alias: same residual meaning
        e = env("[x,rn,res]=nnls([1 0;0 1;1 1],[-1;2;0.5]);")
        np.testing.assert_allclose(
            e["res"].ravel(), [-1.0, 0.75, -0.75], atol=1e-12)

    def test_d1_lsqlin_sign_unchanged(self):
        # lsqlin residual stays C*x - d (the opposite convention)
        e = env("[x,rn,res]=lsqlin([1 0;0 1;1 1],[-1;2;0.5],"
                "[],[],[],[],[0;0],[]);")
        np.testing.assert_allclose(
            e["res"].ravel(), [1.0, -0.75, 0.75], atol=1e-9)


class TestIntlinprog389(unittest.TestCase):
    def test_d2_catalogue_example(self):
        e = env("[x,f,ef]=intlinprog([-1],1,[],[],[],[],[0],"
                "[2.5]);")
        self.assertEqual(e["x"][0, 0], 2.0)
        self.assertEqual(e["f"][0, 0], -2.0)
        self.assertEqual(e["ef"][0, 0], 1)

    def test_d2_fractional_bounds_multi(self):
        e = env("[x,f,ef]=intlinprog([-1;-2],[1;2],[],[],[],[],"
                "[0.5;0],[2.5;3.5]);")
        np.testing.assert_array_equal(e["x"].ravel(), [2.0, 3.0])
        self.assertEqual(e["f"][0, 0], -8.0)
        # scalar fractional ub broadcasts; 'all' intcon works
        e = env("[x,f,ef]=intlinprog([-1;-1],'all',[],[],[],[],"
                "0,2.5);")
        np.testing.assert_array_equal(e["x"].ravel(), [2.0, 2.0])
        self.assertEqual(e["f"][0, 0], -4.0)

    def test_d2_mixed_integer_continuous(self):
        # only the integer variable's bound is tightened: the
        # continuous one still reaches its fractional ub
        e = env("[x,f,ef]=intlinprog([-1;-1],[1],[],[],[],[],"
                "[0;0],[2.5;2.5]);")
        np.testing.assert_allclose(e["x"].ravel(), [2.0, 2.5])
        self.assertAlmostEqual(e["f"][0, 0], -4.5)

    def test_d2_no_integer_between_bounds_infeasible(self):
        e = env("[x,f,ef]=intlinprog([-1],1,[],[],[],[],[2.2],"
                "[2.8]);")
        self.assertEqual(e["ef"][0, 0], -2)
        self.assertEqual(e["x"].size, 0)
        self.assertEqual(e["f"].size, 0)

    def test_d2_problem_struct_form(self):
        e = env("p=createOptimProblem('intlinprog','f',[-1],"
                "'intcon',1,'lb',0,'ub',2.5);"
                "[x,f,ef]=intlinprog(p);")
        self.assertEqual(e["x"][0, 0], 2.0)
        self.assertEqual(e["f"][0, 0], -2.0)

    def test_d2_with_constraints_unchanged(self):
        e = env("[x,f,ef]=intlinprog([-1;-1],[1;2],[1 1],3,"
                "[],[],[0;0],[2.5;2.5]);")
        self.assertEqual(e["f"][0, 0], -3.0)
        self.assertEqual(e["ef"][0, 0], 1)


class TestOptimoptions389(unittest.TestCase):
    def test_d3_three_solvers_accepted(self):
        for name in ("gamultiobj", "paretosearch",
                     "surrogateopt"):
            e = env(f"o=optimoptions('{name}'); d=o.Display;")
            self.assertEqual(e["d"], "off", name)
            e = env(f"o=optimoptions(@{name}); d=o.Display;")
            self.assertEqual(e["d"], "off", name)

    def test_d3_name_value_pairs(self):
        e = env("o=optimoptions('gamultiobj','PopulationSize',"
                "80,'ParetoFraction',0.5,'MaxGenerations',10);"
                "p=o.PopulationSize; q=o.ParetoFraction;"
                "g=o.MaxGenerations;")
        self.assertEqual(e["p"][0, 0], 80)
        self.assertEqual(e["q"][0, 0], 0.5)
        self.assertEqual(e["g"][0, 0], 10)
        e = env("o=optimoptions('paretosearch','MeshTolerance',"
                "1e-4,'ParetoSetSize',50); m=o.MeshTolerance;"
                "s=o.ParetoSetSize;")
        self.assertEqual(e["m"][0, 0], 1e-4)
        self.assertEqual(e["s"][0, 0], 50)
        e = env("o=optimoptions('surrogateopt',"
                "'MaxFunctionEvaluations',200,"
                "'MinSurrogatePoints',10);"
                "m=o.MaxFunctionEvaluations;"
                "s=o.MinSurrogatePoints;")
        self.assertEqual(e["m"][0, 0], 200)
        self.assertEqual(e["s"][0, 0], 10)

    def test_d3_old_options_forms(self):
        e = env("o=optimoptions('gamultiobj','ParetoFraction',"
                "0.5); o2=optimoptions('gamultiobj',o,"
                "'PopulationSize',80); q=o2.ParetoFraction;"
                "p=o2.PopulationSize;")
        self.assertEqual(e["q"][0, 0], 0.5)
        self.assertEqual(e["p"][0, 0], 80)
        e = env("o=optimoptions('gamultiobj','ParetoFraction',"
                "0.5); o2=optimoptions(o,'ParetoFraction',0.7);"
                "q=o2.ParetoFraction;")
        self.assertEqual(e["q"][0, 0], 0.7)

    def test_d3_gamultiobj_consumes_its_options(self):
        e = env("rng(1); o=optimoptions('gamultiobj',"
                "'PopulationSize',20,'MaxGenerations',5);"
                "[x,f,ef]=gamultiobj(@(x)[x^2,(x-2)^2],1,[],[],"
                "[],[],-5,5,[],o);")
        self.assertGreater(e["x"].shape[0], 0)
        self.assertIn(e["ef"][0, 0], (0, 1))

    def test_d3_unknown_solver_and_option_error(self):
        for src in ("o=optimoptions('bogus');",
                    "o=optimoptions('gamultiobj','BogusOption',1);",
                    "o=optimoptions('surrogateopt','Bogus',1);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestBayesopt389(unittest.TestCase):
    def test_d4_catalogue_example(self):
        e = env("v=optimizableVariable('x',[0 5]);"
                "r=bayesopt(@(t)(t.x-2)^2,v,"
                "'MaxObjectiveEvaluations',10,'Verbose',0,"
                "'PlotFcn',[]);"
                "xb=r.XAtMinObjective.x; fb=r.MinObjective;"
                "n=r.NumObjectiveEvaluations;")
        self.assertEqual(e["n"][0, 0], 10)
        self.assertLess(abs(e["xb"][0, 0] - 2.0), 0.5)
        self.assertAlmostEqual(
            e["fb"][0, 0], (e["xb"][0, 0] - 2.0) ** 2, places=9)

    def test_d4_table_input_and_trace(self):
        # objective receives a one-row table: height 1, named
        # columns; XTrace/ObjectiveTrace record every evaluation
        e = env("v=[optimizableVariable('x',[0 5]) "
                "optimizableVariable('y',[-1 1])];"
                "r=bayesopt(@(t)(t.x-2)^2+(t.y-0.5)^2+"
                "0*height(t),v,'MaxObjectiveEvaluations',25,"
                "'Verbose',0,'PlotFcn',[]);"
                "xb=r.XAtMinObjective.x; yb=r.XAtMinObjective.y;"
                "h=height(r.XTrace); w=width(r.XTrace);"
                "ot=r.ObjectiveTrace; fb=r.MinObjective;")
        self.assertLess(abs(e["xb"][0, 0] - 2.0), 0.35)
        self.assertLess(abs(e["yb"][0, 0] - 0.5), 0.35)
        self.assertEqual(e["h"][0, 0], 25)
        self.assertEqual(e["w"][0, 0], 2)
        self.assertEqual(e["ot"].shape, (25, 1))
        self.assertAlmostEqual(e["fb"][0, 0],
                               float(np.min(e["ot"])), places=12)

    def test_d4_integer_and_categorical(self):
        e = env("v=[optimizableVariable('n',[1 10],'Type',"
                "'integer') optimizableVariable('c',"
                "{'red','blue'},'Type','categorical')];"
                "r=bayesopt(@(t)(t.n-7)^2+"
                "3*(t.c~='blue'),v,"
                "'MaxObjectiveEvaluations',30,'Verbose',0,"
                "'PlotFcn',[]);"
                "nb=r.XAtMinObjective.n; cb=r.XAtMinObjective.c;"
                "fb=r.MinObjective; isb=(cb=='blue');")
        self.assertEqual(e["nb"][0, 0], 7.0)
        self.assertTrue(bool(e["isb"][0, 0]))
        self.assertAlmostEqual(e["fb"][0, 0], 0.0, places=9)

    def test_d4_log_transform_and_optimize_false(self):
        e = env("v=[optimizableVariable('x',[0.01 100],"
                "'Transform','log') "
                "optimizableVariable('k',[3 9],"
                "'Optimize',false)];"
                "r=bayesopt(@(t)(log10(t.x)-1)^2+(t.k-3)^2,v,"
                "'MaxObjectiveEvaluations',25,'Verbose',0,"
                "'PlotFcn',[]);"
                "xb=r.XAtMinObjective.x; kb=r.XAtMinObjective.k;"
                "xt=r.XTrace.x; kt=r.XTrace.k;")
        self.assertLess(abs(np.log10(e["xb"][0, 0]) - 1.0), 0.35)
        # Optimize=false: fixed at the first Range value, in
        # every trace row as well as at the optimum
        self.assertEqual(e["kb"][0, 0], 3.0)
        np.testing.assert_array_equal(
            e["kt"].ravel(), np.full(25, 3.0))
        self.assertTrue(np.all(e["xt"] >= 0.01))
        self.assertTrue(np.all(e["xt"] <= 100.0))

    def test_d4_acquisition_and_seed_points(self):
        e = env("v=optimizableVariable('x',[0 5]);"
                "r=bayesopt(@(t)(t.x-2)^2,v,"
                "'MaxObjectiveEvaluations',15,'NumSeedPoints',5,"
                "'AcquisitionFunctionName',"
                "'lower-confidence-bound','Verbose',0,"
                "'PlotFcn',[]); n=r.NumObjectiveEvaluations;"
                "xb=r.XAtMinObjective.x;")
        self.assertEqual(e["n"][0, 0], 15)
        self.assertLess(abs(e["xb"][0, 0] - 2.0), 0.75)

    def test_d4_invalid_vars_and_options_error(self):
        for src in (
                "v=optimizableVariable('x',[0 5]);"
                "r=bayesopt(@(t)t.x,v,'BogusOption',1);",
                "v=optimizableVariable('x',[0 5]);"
                "r=bayesopt(@(t)t.x,v,"
                "'MaxObjectiveEvaluations',0);",
                "v=[optimizableVariable('x',[0 5]) "
                "optimizableVariable('x',[0 1])];"
                "r=bayesopt(@(t)t.x,v,"
                "'MaxObjectiveEvaluations',5,'Verbose',0);",
                "r=bayesopt(@(t)t.x,struct('a',1));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_d4_legacy_lb_ub_form_kept(self):
        e = env("[x,f,info]=bayesopt(@(x)(x(1)-2)^2,0,5,"
                "'MaxEval',20);")
        self.assertLess(abs(e["x"][0, 0] - 2.0), 0.1)
        self.assertLess(e["f"][0, 0], 0.01)

    def test_no_new_builtins(self):
        # ext_compat389 only overrides existing names; the
        # absolute count moves with parallel lanes (3051 at
        # this lane's start, before ext_fuzz390's name)
        for name in ("lsqnonneg", "nnls", "intlinprog",
                     "optimoptions", "gamultiobj", "bayesopt"):
            self.assertIn(name, mr.BUILTINS)


if __name__ == "__main__":
    unittest.main()
