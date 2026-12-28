#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 273 guard (Lane 1): optimization defects D1-D6 (step 270).

Witnesses: MathWorks documented contracts catalogued in
ext_fuzz270.py -- fminbnd requires x1 < x2 (D1); optimoptions
accepts SpecifyObjectiveGradient / SpecifyConstraintGradient and
the objective / nonlcon two-output deal(...) spelling (D2/D3);
optimset('fminunc') returns fminunc defaults TolFun/TolX 1e-6
(D4); optimoptions objects expose StepTolerance /
FunctionTolerance / MaxIterations / MaxFunctionEvaluations for
reading (D5); fminsearch MaxIter 0 returns exitflag 0 at x0
(D6, probable).  Closed forms: min (x-3)^2+(y+1)^2 = 0 at
(3,-1); min (x-2)^2+(y-2)^2 on the unit disk is
2*(2-1/sqrt(2))^2 at (1/sqrt(2), 1/sqrt(2)); min (x-2)^2 with
x^2 <= 1 is 1 at x = 1.
"""
import math
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return np.asarray(mr.run_source(src).env[var], dtype=float)


def env_of(src):
    return mr.run_source(src).env


class TestD1Fminbnd(unittest.TestCase):
    def test_reversed_interval_errors(self):
        with self.assertRaises(Exception):
            env_of("[x,f,ef]=fminbnd(@(x) x^2,2,-2);")

    def test_equal_interval_errors(self):
        with self.assertRaises(Exception):
            env_of("[x,f,ef]=fminbnd(@(x) x^2,1,1);")

    def test_normal_interval_unchanged(self):
        np.testing.assert_allclose(
            val("[x,f,ef]=fminbnd(@(x) (x-2)^2,0,5);x=[x f ef];"),
            [[2, 0, 1]], atol=1e-3)


class TestD4Optimset(unittest.TestCase):
    def test_optimset_fminunc_defaults(self):
        np.testing.assert_allclose(
            val("o=optimset('fminunc');x=[o.TolFun o.TolX];"),
            [[1e-6, 1e-6]])

    def test_optimset_fminunc_handle_form(self):
        np.testing.assert_allclose(
            val("o=optimset(@fminunc);x=o.TolFun;"), [[1e-6]])

    def test_optimset_classic_unchanged(self):
        np.testing.assert_allclose(
            val("o=optimset('fminsearch');x=[o.TolX o.TolFun];"),
            [[1e-4, 1e-4]])
        np.testing.assert_allclose(
            val("o=optimset('TolX',1e-9);x=o.TolX;"), [[1e-9]])


class TestD5ModernFields(unittest.TestCase):
    def test_modern_fields_readable(self):
        np.testing.assert_allclose(
            val("o=optimoptions('fminunc');"
                "x=[o.StepTolerance o.FunctionTolerance];"),
            [[1e-6, 1e-6]])

    def test_modern_fields_track_classic(self):
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon','StepTolerance',1e-9,"
                "'MaxIterations',77);"
                "x=[o.TolX o.StepTolerance o.MaxIter "
                "o.MaxIterations];"),
            [[1e-9, 1e-9, 77, 77]])
        np.testing.assert_allclose(
            val("o=optimoptions('fminunc','TolFun',1e-8);"
                "x=[o.FunctionTolerance o.TolFun];"),
            [[1e-8, 1e-8]])

    def test_augmented_options_still_feed_solvers(self):
        # linprog/fminsearch are not the gradient path: the extra
        # readable fields must not break their options parsing
        np.testing.assert_allclose(
            val("o=optimoptions('linprog','Display','off');"
                "[x,f,ef]=linprog([-1;-1],[1 1],1,[],[],[],[],o);"
                "x=[x' f ef];"),
            [[1, 0, -1, 1]])
        np.testing.assert_allclose(
            val("o=optimoptions('fminsearch');"
                "[x,f,ef]=fminsearch(@(x)(x(1)-1)^2,[0],o);"
                "x=[x f ef];"),
            [[1, 0, 1]], atol=1e-6)


class TestD2ObjectiveGradient(unittest.TestCase):
    def test_specify_objective_gradient_readable(self):
        env = env_of("o=optimoptions('fminunc',"
                     "'SpecifyObjectiveGradient',true);"
                     "x=o.SpecifyObjectiveGradient;")
        self.assertTrue(bool(np.asarray(env["x"]).ravel()[0]))

    def test_fminunc_deal_gradient(self):
        env = env_of(
            "o=optimoptions('fminunc',"
            "'SpecifyObjectiveGradient',true);"
            "[x,f,ef,out,g]=fminunc("
            "@(x) deal((x(1)-3)^2+(x(2)+1)^2,"
            "[2*(x(1)-3);2*(x(2)+1)]),[0;0],o);")
        np.testing.assert_allclose(
            np.asarray(env["x"], dtype=float), [[3], [-1]],
            atol=1e-8)
        np.testing.assert_allclose(
            np.asarray(env["f"], dtype=float), [[0]], atol=1e-12)
        np.testing.assert_allclose(
            np.asarray(env["ef"], dtype=float), [[1]])
        np.testing.assert_allclose(
            np.asarray(env["g"], dtype=float), [[0], [0]], atol=1e-6)
        # supplied gradient: one objective call per BFGS step,
        # not the 2n finite-difference calls per step
        self.assertLessEqual(
            float(np.asarray(env["out"].data[0][0]["funcCount"])
                  .ravel()[0]), 12)

    def test_fminunc_gradient_flag_without_two_outputs_errors(self):
        with self.assertRaises(Exception):
            env_of("o=optimoptions('fminunc',"
                   "'SpecifyObjectiveGradient',true);"
                   "[x,f]=fminunc(@(x) (x-3)^2,0,o);")


class TestD3Nonlcon(unittest.TestCase):
    def test_fmincon_deal_nonlcon(self):
        np.testing.assert_allclose(
            val("[x,f,ef]=fmincon(@(x)(x(1)-2)^2+(x(2)-2)^2,"
                "[0;0],[],[],[],[],[],[],"
                "@(x) deal(x(1)^2+x(2)^2-1,[]));x=[x' f ef];"),
            [[1 / math.sqrt(2), 1 / math.sqrt(2),
              2 * (2 - 1 / math.sqrt(2)) ** 2, 1]], atol=1e-6)

    def test_fmincon_deal_nonlcon_equality(self):
        # min (x-2)^2 s.t. x^2 = 1 -> x = 1, f = 1
        np.testing.assert_allclose(
            val("[x,f,ef]=fmincon(@(x)(x(1)-2)^2,0.5,"
                "[],[],[],[],[],[],"
                "@(x) deal([],x(1)^2-1));x=[x f ef];"),
            [[1, 1, 1]], atol=1e-6)

    def test_specify_constraint_gradient(self):
        env = env_of("o=optimoptions('fmincon',"
                     "'SpecifyConstraintGradient',true);"
                     "x=o.SpecifyConstraintGradient;")
        self.assertTrue(bool(np.asarray(env["x"]).ravel()[0]))
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon',"
                "'SpecifyConstraintGradient',true);"
                "[x,f,ef]=fmincon(@(x)(x(1)-2)^2,0,[],[],[],[],"
                "[],[],@(x) deal(x(1)^2-1,[],2*x(1),[]),o);"
                "x=[x f ef];"),
            [[1, 1, 1]], atol=1e-6)

    def test_fmincon_objective_gradient(self):
        np.testing.assert_allclose(
            val("o=optimoptions('fmincon',"
                "'SpecifyObjectiveGradient',true);"
                "[x,f,ef]=fmincon("
                "@(x) deal((x(1)-2)^2,2*(x(1)-2)),0,[],[],[],[],"
                "-1,1,[],o);x=[x f ef];"),
            [[1, 1, 1]], atol=1e-6)


class TestD6FminsearchZeroIter(unittest.TestCase):
    def test_maxiter_zero_returns_x0_exitflag0(self):
        np.testing.assert_allclose(
            val("o=optimset('MaxIter',0);"
                "[x,f,ef]=fminsearch(@(x) (x-3)^2,1,o);"
                "x=[x f ef];"),
            [[1, 4, 0]])


if __name__ == "__main__":
    unittest.main()
