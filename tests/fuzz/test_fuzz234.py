#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 234 guard: ODE / BVP / DDE family.

Witness: fuzz_234.py, seeded differential fuzz against
analytic solutions, SciPy solve_ivp (rtol 1e-12) and the
documented MathWorks contract -- 477 cases on each of
seeds 234234/2718/42 (1,431 total), mismatches 720/1,431
before ext_fuzz234.py (all 504 new-name cases undefined
plus 216 core-defect cases) and 216/1,431 after, every
remaining mismatch a defect in mr.py classified in
ext_fuzz234.py.  ode113, ode78, ode89, odeget, odextend,
bvp5c, bvpget and bvpxtend were undefined and are
registered in ext_fuzz234.py.  Exact: core solver values
for real problems (ode45/ode23/ode15s/ode23s/ode23t/
ode23tb vs analytic + SciPy; complex is defect 10),
multi-point tspan, events with direction (ode15s at t0
is defect 9), MaxStep, InitialStep, AbsTol vector +
NormControl, reverse integration, row y0, Stats,
sol+deval, bvp4c and dde23 values, and the error
contract.

TestOdeGreen pins correct behaviour that already holds
(including the eight new names).  TestCoreDefects234
encodes the correct MATLAB behaviour per defect class
(red until the coordinator patches mr.py):
  1. odeset's ten missing fields + odeset(old, newopts).
  2. bvpset's three missing fields + bvpset(old, newopts)
     + unknown-field message naming the field.
  3. sol.xe/ye/ie with Events and sol.extdata.
  4. deval(sol, t, idx).
  5. ode45/ode23 honour Mass.
  6. ode15s honours OutputFcn stop status.
  7. bvpinit parameters, bvp4c unknown parameters,
     sol.parameters.
  8. NonNegative enforced by ode45.
  9. ode15s does not report an event at t0.
 10. Implicit solvers (ode15s/ode23s/ode23t/ode23tb)
     keep the imaginary part of a complex solution.
"""
import math
import unittest

import numpy as np

import mr


def val(src, var="x"):
    return mr.run_source(src).env[var]


class TestOdeGreen(unittest.TestCase):
    def test_missing_solvers_values(self):
        for solver in ("ode113", "ode78", "ode89"):
            got = val(f"[t,y]={solver}(@(t,y) -2*y,[0 1],1,"
                      "odeset('RelTol',1e-10,"
                      "'AbsTol',1e-12));x=y(end);")
            self.assertAlmostEqual(got[0, 0], math.exp(-2),
                                   places=8, msg=solver)
            got = val(f"sol={solver}(@(t,y) [y(2);-y(1)],"
                      "[0 1],[0;1],odeset('RelTol',1e-10));"
                      "x=deval(sol,0.5);")
            np.testing.assert_allclose(
                got.ravel(),
                [math.sin(0.5), math.cos(0.5)], atol=1e-7)

    def test_missing_solvers_events_sol_mass(self):
        src = ("function [v,ist,d]=ev(t,y)\n"
               "v=y-0.5; ist=1; d=0;\nend\n"
               "sol=ode89(@(t,y) -y,[0 5],1,"
               "odeset('Events',@ev,'RelTol',1e-10));"
               "x=[sol.xe;sol.ye;sol.ie];")
        np.testing.assert_allclose(
            val(src).ravel(), [math.log(2), 0.5, 1],
            atol=1e-7)
        got = val("[t,y]=ode78(@(t,y) -y,[0 1],1,"
                  "odeset('Mass',2,'RelTol',1e-10));"
                  "x=y(end);")
        self.assertAlmostEqual(got[0, 0], math.exp(-0.5),
                               places=8)

    def test_missing_solvers_tspan_and_errors(self):
        got = val("[t,y]=ode113(@(t,y) -y,[0 0.5 1],1);"
                  "x=[t y];")
        np.testing.assert_allclose(
            got, [[0, 1], [0.5, math.exp(-0.5)],
                  [1, math.exp(-1)]], atol=1e-4)
        for src in ("[t,y]=ode113(@(t,y)-y,[0 0],1);",
                    "[t,y]=ode78(@(t,y)-y,[0 1],NaN);",
                    "[t,y]=ode89(@(t,y)-y,[0 1],1,"
                    "odeset('RelTol',-1));"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_odeget_bvpget(self):
        self.assertEqual(
            val("x=odeget(odeset('RelTol',1e-6),'RELTOL');")
            [0, 0], 1e-6)
        self.assertEqual(
            val("x=odeget(odeset('RelTol',1e-6),"
                "'AbsTol',1e-9);")[0, 0], 1e-9)
        self.assertEqual(
            val("x=isempty(odeget(odeset('RelTol',1e-6),"
                "'MaxStep'));")[0, 0], 1)
        self.assertEqual(
            val("x=bvpget(bvpset('AbsTol',1e-7),'abstol');")
            [0, 0], 1e-7)
        # odeget knows fields core odeset cannot set yet
        self.assertEqual(
            val("x=isempty(odeget(odeset('RelTol',1e-6),"
                "'NonNegative'));")[0, 0], 1)
        for src in ("x=odeget(odeset('RelTol',1e-6),'Nope');",
                    "x=bvpget(bvpset('RelTol',1e-6),'Nope');"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)

    def test_odextend(self):
        got = val("sol=ode45(@(t,y) -y,[0 1],1,"
                  "odeset('RelTol',1e-10));"
                  "s2=odextend(sol,@(t,y) -y,2);"
                  "x=[s2.x(1);s2.x(end);s2.y(end)];")
        np.testing.assert_allclose(
            got.ravel(), [0, 2, math.exp(-2)], atol=1e-7)
        got = val("sol=ode89(@(t,y) -y,[0 1],1,"
                  "odeset('RelTol',1e-10));"
                  "s2=odextend(sol,[],2);x=s2.y(end);")
        self.assertAlmostEqual(got[0, 0], math.exp(-2),
                               places=8)
        got = val("sol=ode45(@(t,y) -y,[0 1],1);"
                  "s2=odextend(sol,@(t,y) -y,2,3,"
                  "odeset('RelTol',1e-10));x=s2.y(end);")
        self.assertAlmostEqual(got[0, 0], 3 * math.exp(-1),
                               places=8)
        with self.assertRaises(mr.EvalError):
            mr.run_source(
                "sol=ode45(@(t,y)-y,[0 1],1);"
                "s2=odextend(sol,@(t,y)-y,1);")

    def test_bvp5c_values_params_jacobian(self):
        got = val("sol=bvp5c(@(x,y) [y(2);-y(1)],"
                  "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                  "bvpinit(linspace(0,1,5),[0;1]),"
                  "bvpset('RelTol',1e-9,'AbsTol',1e-11));"
                  "x=deval(sol,0.5);")
        np.testing.assert_allclose(
            got.ravel(), [math.sin(0.5), math.cos(0.5)],
            atol=1e-7)
        got = val("si=bvpinit(linspace(0,1,5),1);"
                  "si.parameters=1;"
                  "sol=bvp5c(@(x,y,p) p*y,"
                  "@(ya,yb,p) [ya-1;yb-exp(2)],si);"
                  "x=sol.parameters;")
        self.assertAlmostEqual(got[0, 0], 2.0, places=6)
        got = val("o=struct('FJacobian',"
                  "@(x,y) [0 1;-1 0],'RelTol',1e-9);"
                  "sol=bvp5c(@(x,y) [y(2);-y(1)],"
                  "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                  "bvpinit(linspace(0,1,5),[0;1]),o);"
                  "x=deval(sol,0.5);")
        np.testing.assert_allclose(
            got.ravel(), [math.sin(0.5), math.cos(0.5)],
            atol=1e-6)

    def test_bvpxtend(self):
        got = val("sol=bvp4c(@(x,y) [y(2);-y(1)],"
                  "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                  "bvpinit(linspace(0,1,5),[0;1]));"
                  "si=bvpxtend(sol,2,[sin(2);cos(2)]);"
                  "sol2=bvp4c(@(x,y) [y(2);-y(1)],"
                  "@(ya,yb) [ya(1);yb(1)-sin(2)],si);"
                  "x=[sol2.x(end);deval(sol2,1.5)];")
        np.testing.assert_allclose(
            got.ravel(),
            [2, math.sin(1.5), math.cos(1.5)], atol=1e-4)
        got = val("sol=bvp5c(@(x,y) [y(2);-y(1)],"
                  "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                  "bvpinit(linspace(0,1,5),[0;1]));"
                  "si=bvpxtend(sol,2,'linear');"
                  "x=[si.x(end);si.y(:,end)];")
        self.assertEqual(got[0, 0], 2.0)
        with self.assertRaises(mr.EvalError):
            mr.run_source(
                "sol=bvp4c(@(x,y) [y(2);-y(1)],"
                "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                "bvpinit(linspace(0,1,5),[0;1]));"
                "si=bvpxtend(sol,0.5);")

    def test_core_exact_pins(self):
        got = val("[t,y]=ode45(@(t,y) -y,[0 1],1,"
                  "odeset('RelTol',1e-10));x=y(end);")
        self.assertAlmostEqual(got[0, 0], math.exp(-1),
                               places=8)
        got = val("[t,y]=dde23(@(t,y,Z) -Z,1,1,[0 2],"
                  "ddeset('RelTol',1e-9));x=y(end);")
        self.assertAlmostEqual(got[0, 0], -0.5, places=6)
        got = val("sol=bvp4c(@(x,y) [y(2);2],"
                  "@(ya,yb) [ya(1);yb(1)],"
                  "bvpinit(linspace(0,1,5),[0;0]));"
                  "x=deval(sol,0.5);")
        np.testing.assert_allclose(got.ravel(), [-0.25, 0],
                                   atol=1e-6)


class TestCoreDefects234(unittest.TestCase):
    def test_1_odeset_fields_and_merge(self):
        for src in ("o=odeset('NonNegative',1);",
                    "o=odeset('Vectorized','on');",
                    "o=odeset('JPattern',sparse(1));",
                    "o=odeset('MassSingular','yes');",
                    "o=odeset('InitialSlope',0);",
                    "o=odeset('MaxOrder',3);"):
            mr.run_source(src)
        got = val("o=odeset(odeset('RelTol',1e-6),"
                  "odeset('AbsTol',1e-9));"
                  "x=[o.RelTol;o.AbsTol];")
        np.testing.assert_allclose(got.ravel(), [1e-6, 1e-9])

    def test_2_bvpset_fields_merge_message(self):
        for src in ("o=bvpset('FJacobian',@(x,y) [0 1;-1 0]);",
                    "o=bvpset('Vectorized','on');"):
            mr.run_source(src)
        got = val("o=bvpset(bvpset('RelTol',1e-6),"
                  "bvpset('AbsTol',1e-9));"
                  "x=[o.RelTol;o.AbsTol];")
        np.testing.assert_allclose(got.ravel(), [1e-6, 1e-9])
        with self.assertRaises(mr.EvalError) as cm:
            mr.run_source("o=bvpset('NoSuchField',1);")
        self.assertIn("NoSuchField", str(cm.exception))

    def test_3_sol_event_fields_extdata(self):
        src = ("function [v,ist,d]=ev(t,y)\n"
               "v=y-0.5; ist=1; d=0;\nend\n"
               "sol=ode45(@(t,y) -y,[0 5],1,"
               "odeset('Events',@ev,'RelTol',1e-9));"
               "x=[sol.xe;sol.ye;sol.ie];")
        np.testing.assert_allclose(
            val(src).ravel(), [math.log(2), 0.5, 1],
            atol=1e-6)
        self.assertEqual(
            val("sol=ode45(@(t,y)-y,[0 1],1);"
                "x=isstruct(sol.extdata);")[0, 0], 1)

    def test_4_deval_idx(self):
        got = val("sol=ode45(@(t,y) [y(2);-y(1)],[0 1],"
                  "[0;1],odeset('RelTol',1e-10));"
                  "x=deval(sol,0.5,2);")
        self.assertAlmostEqual(got[0, 0], math.cos(0.5),
                               places=7)

    def test_5_ode45_ode23_mass(self):
        for solver in ("ode45", "ode23"):
            got = val(f"[t,y]={solver}(@(t,y) -y,[0 1],1,"
                      "odeset('Mass',2,'RelTol',1e-9));"
                      "x=y(end);")
            self.assertAlmostEqual(
                got[0, 0], math.exp(-0.5), places=6,
                msg=solver)

    def test_6_ode15s_outputfcn_stop(self):
        got = val("function s=of(t,y,flag)\n s=1;\nend\n"
                  "[t,y]=ode15s(@(t,y) -y,[0 5],1,"
                  "odeset('OutputFcn',@of));x=t(end);")
        self.assertLess(got[0, 0], 5.0)

    def test_7_bvp_parameters(self):
        got = val("si=bvpinit(linspace(0,1,5),1,1);"
                  "sol=bvp4c(@(x,y,p) p*y,"
                  "@(ya,yb,p) [ya-1;yb-exp(2)],si);"
                  "x=sol.parameters;")
        self.assertAlmostEqual(got[0, 0], 2.0, places=5)
        self.assertEqual(
            val("sol=bvp4c(@(x,y) [y(2);-y(1)],"
                "@(ya,yb) [ya(1);yb(1)-sin(1)],"
                "bvpinit(linspace(0,1,5),[0;1]));"
                "x=isfield(sol,'parameters');")[0, 0], 1)

    def test_9_ode15s_no_event_at_t0(self):
        got = val("function [v,ist,d]=ev(t,y)\n"
                  "v=y(1); ist=0; d=1;\nend\n"
                  "[t,y,te,ye,ie]=ode15s(@(t,y) "
                  "[y(2);-y(1)],[0 7],[0;1],"
                  "odeset('Events',@ev,'RelTol',1e-9));"
                  "x=te;")
        np.testing.assert_allclose(
            got.ravel(), [2 * math.pi], atol=1e-5)

    def test_10_implicit_complex(self):
        for solver in ("ode15s", "ode23s", "ode23t",
                       "ode23tb"):
            got = val(f"[t,y]={solver}(@(t,y) 1i*y,[0 1],1,"
                      "odeset('RelTol',1e-10));x=y(end);")
            self.assertAlmostEqual(
                got[0, 0], complex(math.cos(1),
                                   math.sin(1)),
                places=6, msg=solver)

    def test_8_nonnegative(self):
        got = val("[t,y]=ode45(@(t,y) -1,[0 2],0.5,"
                  "odeset('NonNegative',1));x=min(y);")
        self.assertGreaterEqual(got[0, 0], -1e-12)


if __name__ == "__main__":
    unittest.main()
