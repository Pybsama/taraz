#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 314 guard: optimization family, second pass.

Witness: fuzz314_scratch.py -- seeds 314314/2718/42 vs SciPy,
exact enumeration and analytic references adapted to the
documented MathWorks contract; 196 mismatches / 790 elements
before ext_fuzz314, 139 / 790 after (the three missing
documented names added there: fseminf, checkGradients,
resetoptions, 57 elements).  Remaining mismatches are the
catalogued core defects D2-D8 in fuzz314-fa.md, pinned below
as expectedFailure.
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
    return np.asarray(env(src)[var], dtype=complex)


SEMINF = (
    "function [c,ceq,K,s]=seminfcon314(x,s)\n"
    " c=[]; ceq=[];\n"
    " if isnan(s(1,1)), s=[0.01 0]; end\n"
    " t=0:s(1):1;\n"
    " K=x-(1-(t-0.5).^2);\n"
    "end\n")


class TestOptimizationGreen314(unittest.TestCase):
    def test_new_fseminf(self):
        # min (x-2)^2 s.t. x <= 1-(t-0.5)^2 for all t in [0,1]:
        # tightest at the ends, x = 0.75
        np.testing.assert_allclose(
            val(SEMINF + "[x,f,ef,o,l]=fseminf(@(x) (x-2)^2,0,1,"
                "@seminfcon314); x=[x f ef l.lower l.upper];"),
            [[0.75, 1.5625, 1, 0, 0]], atol=1e-6)
        np.testing.assert_allclose(
            val(SEMINF + "[x,f,ef]=fseminf(@(x) (x-2)^2,0,1,"
                "@seminfcon314,[],[],[],[],0,2); x=[x ef];"),
            [[0.75, 1]], atol=1e-6)
        # inconsistent bounds: documented x = x0, fval = []
        np.testing.assert_allclose(
            val(SEMINF + "[x,f,ef]=fseminf(@(x) x^2,0.5,1,"
                "@seminfcon314,[],[],[],[],2,1);"
                " x=[x ef size(f)];"),
            [[0.5, -2, 0, 0]])
        for bad in (SEMINF + "x=fseminf(@(x) x^2,0,0,"
                    "@seminfcon314);",
                    SEMINF + "x=fseminf(@(x) x^2,0,1.5,"
                    "@seminfcon314);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_check_gradients(self):
        np.testing.assert_allclose(
            val("[v,e]=checkGradients(@(x) deal((x(1)-1)^2+"
                "(x(2)-2)^2,[2*(x(1)-1);2*(x(2)-2)]),[0;0]);"
                " x=[v max(abs(e.Objective(:)))];"),
            [[1, 0]], atol=1e-3)
        # half the true gradient is wrong, right within 0.9
        np.testing.assert_allclose(
            val("v=checkGradients(@(x) deal((x-1)^2,x-1),0); x=v;"),
            [[0]])
        np.testing.assert_allclose(
            val("v=checkGradients(@(x) deal((x-1)^2,x-1),0,"
                "'Tolerance',0.9); x=v;"), [[1]])
        np.testing.assert_allclose(
            val("[v,e]=checkGradients(@(x) deal([x(1)^2;x(2)^2],"
                "diag([2*x(1) 2*x(2)])),[1;2]);"
                " x=[v size(e.Objective)];"), [[1, 2, 2]])
        np.testing.assert_allclose(
            val("function [c,ceq,gc,gceq]=con314(x)\n"
                " c=x(1)^2+x(2)^2-1; ceq=x(1)-x(2);\n"
                " gc=[2*x(1);2*x(2)]; gceq=[1;-1];\n"
                "end\n"
                "[v,e]=checkGradients(@con314,[0.3;0.4],"
                "'IsConstraint',true); x=v;"), [[1, 1]])
        np.testing.assert_allclose(
            val("v=checkGradients(@(x,xd) deal(x*exp(xd),exp(xd)),"
                "{1 [0;1]}); x=v;"), [[1]])
        for bad in ("x=checkGradients(@(x) deal(x^2,2*x),0,"
                    "'Tolerance',-1);",
                    "x=checkGradients(@(x) deal(x^2,2*x),0,"
                    "'Bogus',1);"):
            with self.assertRaises(Exception):
                env(bad)

    def test_new_resetoptions(self):
        np.testing.assert_allclose(
            val("o=resetoptions(optimoptions('fminunc',"
                "'StepTolerance',1e-9),'StepTolerance');"
                " x=o.StepTolerance;"), [[1e-6]], atol=1e-12)
        np.testing.assert_allclose(
            val("o=resetoptions(optimoptions('fmincon',"
                "'Algorithm','sqp','MaxIterations',20000),"
                "'MaxIterations'); x=o.MaxIterations;"), [[400]])
        np.testing.assert_allclose(
            val("o=resetoptions(optimoptions('fminunc',"
                "'StepTolerance',1e-9,'FunctionTolerance',1e-9),"
                "{'StepTolerance','FunctionTolerance'});"
                " x=[o.StepTolerance o.FunctionTolerance];"),
            [[1e-6, 1e-6]], atol=1e-12)
        self.assertEqual(
            env("o=resetoptions(optimoptions('fmincon',"
                "'Algorithm','sqp'),'Algorithm'); x=o.Algorithm;")
            ["x"], "interior-point")
        with self.assertRaises(Exception):
            env("x=resetoptions(optimoptions('fminunc'),"
                "'NoSuchOption');")

    def test_exact_existing_families(self):
        # fmincon Hessian is the Lagrangian Hessian 2Q
        np.testing.assert_allclose(
            val("[x,f,ef,o,l,g,h]=fmincon(@(x) (x(1)-2)^2+"
                "4*(x(2)-2)^2,[0;0],[1 1],1); x=h;"),
            [[2, 0], [0, 8]], atol=1e-4)
        # KKT multipliers: linprog / lsqnonneg / coneprog value
        np.testing.assert_allclose(
            val("[x,f,ef,o,l]=linprog([-1;-1],[1 1],1,[],[],"
                "[0;0],[2;2]); x=[x' f l.ineqlin'];"),
            [[1, 0, -1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("[x,rn,r,ef,o,l]=lsqnonneg(eye(2),[3;-1]);"
                " x=[x' rn l'];"), [[3, 0, 1, 0, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("[x,f,ef]=coneprog([1;0],"
                "secondordercone(eye(2),[0;0],[0;0],-1));"
                " x=[x' f ef];"), [[-1, 0, -1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("[x,f,mx,ef]=fminimax(@(x) [(x-1)^2;(x+1)^2],0);"
                " x=[x mx ef];"), [[0, 1, 1]], atol=1e-8)


class TestCoreDefects314(unittest.TestCase):
    def test_d2_fminunc_hessian_and_stepsize(self):
        # documented sixth output is the Hessian at x, and
        # output carries stepsize
        np.testing.assert_allclose(
            val("[x,f,ef,o,g,h]=fminunc(@(x) (x(1)-1)^2+"
                "4*(x(2)-2)^2,[0;0]); x=h;"),
            [[2, 0], [0, 8]], atol=1e-4)
        val("[x,f,ef,o]=fminunc(@(x) (x-1)^2,0); x=o.stepsize;")

    def test_d3_fminimax_lambda(self):
        # documented [x,fval,maxfval,exitflag,output,lambda]
        np.testing.assert_allclose(
            val("[x,f,mx,ef,o,l]=fminimax(@(x) [(x-1)^2;"
                "(x+1)^2],0); x=[x mx ef];"),
            [[0, 1, 1]], atol=1e-8)

    def test_d4_intlinprog_output_fields(self):
        # documented output.relativegap/absolutegap/
        # numfeaspoints/numnodes/constrviolation/message
        np.testing.assert_allclose(
            val("[x,f,ef,o]=intlinprog([-3;-5],[1 2],"
                "[1 0;0 2;3 2],[4;12;18]);"
                " x=[o.relativegap o.absolutegap "
                "o.constrviolation];"),
            [[0, 0, 0]], atol=1e-9)
        got = val("[x,f,ef,o]=intlinprog([-3;-5],[1 2],"
                  "[1 0;0 2;3 2],[4;12;18]);"
                  " x=[o.numnodes o.numfeaspoints];")
        self.assertTrue((got >= 0).all() and got[0, 1] >= 1)

    def test_d5_coneprog_lambda_soc(self):
        # min x1 s.t. ||x||<=1: stationarity [1;0] +
        # lambda.soc * x/||x|| = 0 at x=[-1;0] gives soc = 1
        np.testing.assert_allclose(
            val("[x,f,ef,o,l]=coneprog([1;0],"
                "secondordercone(eye(2),[0;0],[0;0],-1));"
                " x=l.soc;"), [[1]], atol=1e-6)

    def test_d6_problem_structure_forms(self):
        # documented solver(problem) for every solver, and
        # createOptimProblem for fminimax/fgoalattain
        np.testing.assert_allclose(
            val("p=createOptimProblem('fmincon','objective',"
                "@(x) (x-2)^2,'x0',0,'lb',0,'ub',1);"
                " [x,f,ef]=fmincon(p); x=[x f ef];"),
            [[1, 1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("p=createOptimProblem('fminunc','objective',"
                "@(x) (x-2)^2,'x0',0); [x,f,ef]=fminunc(p);"
                " x=[x ef];"), [[2, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("p=createOptimProblem('intlinprog','f',[-1;-1],"
                "'intcon',[1 2],'Aineq',[1 1],'bineq',1,"
                "'lb',[0;0]); [x,f,ef]=intlinprog(p);"
                " x=[f ef];"), [[-1, 1]], atol=1e-8)
        np.testing.assert_allclose(
            val("p=createOptimProblem('fminimax','objective',"
                "@(x) [(x-1)^2;(x+1)^2],'x0',0);"
                " [x,f,mx,ef]=fminimax(p); x=[x mx ef];"),
            [[0, 1, 1]], atol=1e-8)

    def test_d7_optimoptions_defaults_and_forms(self):
        # documented fmincon defaults: interior-point, Display
        # final, MaxFunctionEvaluations 3000, Constraint/
        # OptimalityTolerance 1e-6; optimoptions(@solver),
        # optimoptions(solver,oldoptions), FiniteDifferenceType,
        # optimoptions for lsqlin/fgoalattain/coneprog/fseminf,
        # optimset TolCon
        self.assertEqual(
            env("o=optimoptions('fmincon'); x=o.Algorithm;")["x"],
            "interior-point")
        self.assertEqual(
            env("o=optimoptions('fmincon'); x=o.Display;")["x"],
            "final")
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon');"
                " x=[o.MaxFunctionEvaluations "
                "o.ConstraintTolerance o.OptimalityTolerance];"),
            [[3000, 1e-6, 1e-6]], atol=1e-12)
        np.testing.assert_allclose(
            val("o=optimoptions('fminunc'); x=o.MaxIterations;"),
            [[400]])
        env("o=optimoptions(@fmincon,'Display','off'); x=1;")
        env("o=optimoptions('lsqlin'); x=1;")
        np.testing.assert_allclose(
            val("o=optimset('fmincon'); x=o.TolCon;"),
            [[1e-6]], atol=1e-12)

    def test_d8_invalid_accepted(self):
        # unknown Algorithm value and unknown optimget name
        # must error, not silently pass
        with self.assertRaises(Exception):
            env("[x,f,ef]=fmincon(@(x) x^2,0,[],[],[],[],[],[],"
                "[],optimoptions('fmincon','Algorithm','bogus'));")
        with self.assertRaises(Exception):
            env("x=optimget(optimset(),'NoSuchOption');")


if __name__ == "__main__":
    unittest.main()
