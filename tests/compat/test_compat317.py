#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 317 guard (Lane 1): optimization defects D2-D8 from
fuzz314-fa.md, closed in ext_compat317.py.

Witnesses are the documented MathWorks contracts catalogued
there plus analytic KKT stationarity: min (x1-1)^2+4(x2-2)^2
has Hessian diag([2 8]) at (1,2); min max((x-1)^2,(x+1)^2)
s.t. x>=1/2 sits at x=1/2 with active objective gradient 3,
so lambda.lower = 3; min x1 s.t. ||x||<=1 sits at (-1,0)
with stationarity [1;0] + lambda.soc*[-1;0] = 0, so
lambda.soc = 1.  Every test method below was red before
ext_compat317 (verified by moving the module away).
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


class TestD2FminuncHessian(unittest.TestCase):
    def test_hessian_is_hessian_and_stepsize_exists(self):
        np.testing.assert_allclose(
            val("[x,f,ef,o,g,h]=fminunc(@(x) (x(1)-1)^2+"
                "4*(x(2)-2)^2,[0;0]); x=h;"),
            [[2, 0], [0, 8]], atol=1e-4)
        got = val("[x,f,ef,o]=fminunc(@(x) (x-1)^2,0);"
                  " x=[x f ef o.stepsize];")
        np.testing.assert_allclose(got[0, :3], [1, 0, 1],
                                   atol=1e-8)
        self.assertTrue(np.isfinite(got[0, 3])
                        and got[0, 3] >= 0)

    def test_gradient_path_hessian(self):
        np.testing.assert_allclose(
            val("o=optimoptions('fminunc',"
                "'SpecifyObjectiveGradient',true);"
                "[x,f,ef,out,g,h]=fminunc(@(x) deal("
                "(x(1)-1)^2+4*(x(2)-2)^2,"
                "[2*(x(1)-1);8*(x(2)-2)]),[0;0],o); x=h;"),
            [[2, 0], [0, 8]], atol=1e-4)


class TestD3FminimaxLambda(unittest.TestCase):
    def test_sixth_output_lambda(self):
        np.testing.assert_allclose(
            val("[x,f,mx,ef,o,l]=fminimax(@(x) [(x-1)^2;"
                "(x+1)^2],0);"
                " x=[x mx ef l.lower l.upper];"),
            [[0, 1, 1, 0, 0]], atol=1e-8)

    def test_lambda_lower_stationarity(self):
        # x = 1/2, active objective (x+1)^2 gradient 3,
        # stationarity 3 - lambda.lower = 0
        np.testing.assert_allclose(
            val("[x,f,mx,ef,o,l]=fminimax(@(x) [(x-1)^2;"
                "(x+1)^2],0,[],[],[],[],0.5,[]);"
                " x=[x mx l.lower l.upper];"),
            [[0.5, 2.25, 3, 0]], atol=1e-6)


class TestD4IntlinprogOutput(unittest.TestCase):
    def test_documented_output_fields(self):
        np.testing.assert_allclose(
            val("[x,f,ef,o]=intlinprog([-3;-5],[1 2],"
                "[1 0;0 2;3 2],[4;12;18]);"
                " x=[x' f ef o.relativegap o.absolutegap "
                "o.constrviolation];"),
            [[2, 6, -36, 1, 0, 0, 0]], atol=1e-9)
        got = val("[x,f,ef,o]=intlinprog([-3;-5],[1 2],"
                  "[1 0;0 2;3 2],[4;12;18]);"
                  " x=[o.numnodes o.numfeaspoints];")
        self.assertTrue((got >= 0).all() and got[0, 1] >= 1)
        self.assertIsInstance(
            env("[x,f,ef,o]=intlinprog([-3;-5],[1 2],"
                "[1 0;0 2;3 2],[4;12;18]); x=o.message;")["x"],
            str)


class TestD5ConeprogLambda(unittest.TestCase):
    def test_lambda_soc_stationarity(self):
        np.testing.assert_allclose(
            val("[x,f,ef,o,l]=coneprog([1;0],"
                "secondordercone(eye(2),[0;0],[0;0],-1));"
                " x=[x' f ef l.soc l.lower' l.upper'];"),
            [[-1, 0, -1, 1, 1, 0, 0, 0, 0]], atol=1e-6)


class TestD6ProblemForms(unittest.TestCase):
    def test_fmincon_fminunc_problem(self):
        np.testing.assert_allclose(
            val("p=createOptimProblem('fmincon','objective',"
                "@(x) (x-2)^2,'x0',0,'lb',0,'ub',1);"
                " [x,f,ef]=fmincon(p); x=[x f ef];"),
            [[1, 1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("p=createOptimProblem('fminunc','objective',"
                "@(x) (x-2)^2,'x0',0); [x,f,ef]=fminunc(p);"
                " x=[x ef];"), [[2, 1]], atol=1e-8)

    def test_intlinprog_lsqnonlin_problem(self):
        np.testing.assert_allclose(
            val("p=createOptimProblem('intlinprog','f',[-1;-1],"
                "'intcon',[1 2],'Aineq',[1 1],'bineq',1,"
                "'lb',[0;0]); [x,f,ef,o]=intlinprog(p);"
                " x=[f ef o.relativegap];"),
            [[-1, 1, 0]], atol=1e-9)
        np.testing.assert_allclose(
            val("p=createOptimProblem('lsqnonlin','objective',"
                "@(x) x-2,'x0',0); [x,r]=lsqnonlin(p); x=[x r];"),
            [[2, 0]], atol=1e-8)

    def test_fminimax_fgoalattain_create_and_problem(self):
        np.testing.assert_allclose(
            val("p=createOptimProblem('fminimax','objective',"
                "@(x) [(x-1)^2;(x+1)^2],'x0',0);"
                " [x,f,mx,ef]=fminimax(p); x=[x mx ef];"),
            [[0, 1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("p=createOptimProblem('fgoalattain',"
                "'objective',@(x) [(x-1)^2;(x+1)^2],'x0',0,"
                "'goal',[0;0],'weight',[1;1]);"
                " [x,f,g,ef]=fgoalattain(p); x=[x g ef];"),
            [[0, 1, 1]], atol=1e-6)

    def test_problem_solver_mismatch_errors(self):
        np.testing.assert_allclose(
            val("p=createOptimProblem('fminimax','objective',"
                "@(x) [(x-1)^2;(x+1)^2],'x0',0);"
                " [x,f,mx,ef]=fminimax(p); x=[x mx ef];"),
            [[0, 1, 1]], atol=1e-8)
        with self.assertRaises(Exception):
            env("p=createOptimProblem('fminunc','objective',"
                "@(x) (x-2)^2,'x0',0); [x,f]=fmincon(p);")
        with self.assertRaises(Exception):
            env("p=createOptimProblem('fminimax','bogus',1);")


class TestD7Optimoptions(unittest.TestCase):
    def test_fmincon_defaults(self):
        self.assertEqual(
            env("o=optimoptions('fmincon'); x=o.Algorithm;")["x"],
            "interior-point")
        self.assertEqual(
            env("o=optimoptions('fmincon'); x=o.Display;")["x"],
            "final")
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon');"
                " x=[o.MaxFunctionEvaluations "
                "o.ConstraintTolerance o.OptimalityTolerance "
                "o.TolCon];"),
            [[3000, 1e-6, 1e-6, 1e-6]], atol=1e-12)

    def test_fminunc_fsolve_defaults(self):
        self.assertEqual(
            env("o=optimoptions('fminunc'); x=o.Display;")["x"],
            "final")
        np.testing.assert_allclose(
            val("o=optimoptions('fminunc'); x=o.MaxIterations;"),
            [[400]])
        self.assertEqual(
            env("o=optimoptions('fsolve'); x=o.Algorithm;")["x"],
            "trust-region-dogleg")

    def test_handle_and_oldoptions_forms(self):
        self.assertEqual(
            env("o=optimoptions(@fmincon,'Display','off');"
                " x=o.Display;")["x"], "off")
        np.testing.assert_allclose(
            val("o0=optimoptions('fminunc','StepTolerance',"
                "1e-9); o=optimoptions('fminunc',o0,"
                "'Display','off'); x=o.StepTolerance;"),
            [[1e-9]], atol=1e-15)

    def test_new_solvers_and_finite_difference_type(self):
        for solver in ("lsqlin", "fgoalattain", "coneprog",
                       "fseminf"):
            env(f"o=optimoptions('{solver}'); x=1;")
        self.assertEqual(
            env("o=optimoptions('fminunc',"
                "'FiniteDifferenceType','central');"
                " x=o.FiniteDifferenceType;")["x"], "central")
        self.assertEqual(
            env("o=optimoptions('fmincon');"
                " x=o.FiniteDifferenceType;")["x"], "forward")
        with self.assertRaises(Exception):
            env("o=optimoptions('fminunc',"
                "'FiniteDifferenceType','bogus');")

    def test_optimset_tolcon_and_explicit_values_kept(self):
        np.testing.assert_allclose(
            val("o=optimset('fmincon'); x=o.TolCon;"),
            [[1e-6]], atol=1e-12)
        np.testing.assert_allclose(
            val("o=optimset('TolCon',1e-8);"
                " x=[o.TolCon o.ConstraintTolerance];"),
            [[1e-8, 1e-8]], atol=1e-15)
        # explicit values are not overwritten by defaults
        self.assertEqual(
            env("o=optimoptions('fmincon','Algorithm','sqp',"
                "'Display','off'); x=o.Algorithm;")["x"], "sqp")
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon',"
                "'MaxFunctionEvaluations',50);"
                " x=o.MaxFunctionEvaluations;"), [[50]])


class TestD8InvalidAccepted(unittest.TestCase):
    def test_unknown_algorithm_errors(self):
        with self.assertRaises(Exception):
            env("[x,f,ef]=fmincon(@(x) x^2,0,[],[],[],[],[],"
                "[],[],optimoptions('fmincon','Algorithm',"
                "'bogus'));")
        with self.assertRaises(Exception):
            env("o=optimset('Algorithm','bogus');"
                " [x,f]=fmincon(@(x) x^2,0,[],[],[],[],[],[],"
                "[],o);")
        # a documented algorithm still solves
        np.testing.assert_allclose(
            val("[x,f,ef]=fmincon(@(x) (x-2)^2,0,[],[],[],[],"
                "0,1,[],optimoptions('fmincon','Algorithm',"
                "'sqp','Display','off')); x=[x f ef];"),
            [[1, 1, 1]], atol=1e-8)

    def test_unknown_optimget_name_errors(self):
        with self.assertRaises(Exception):
            env("x=optimget(optimset(),'NoSuchOption');")
        np.testing.assert_allclose(
            val("x=optimget(optimset('TolX',1e-9),'TolX');"),
            [[1e-9]], atol=1e-15)
        np.testing.assert_allclose(
            val("x=optimget(optimset(),'TolX',1e-4);"),
            [[1e-4]], atol=1e-15)


if __name__ == "__main__":
    unittest.main()
