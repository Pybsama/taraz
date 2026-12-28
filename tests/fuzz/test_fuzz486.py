#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 486 MPC Toolbox core neighbours (Lane 2).

Differential fuzz (three seeds 486486, 2718, 42) vs an independent
simulation-form QP reference in fuzz_486.py and the documented
MathWorks example (Plant=ss(0.8,0.5,0.25,0,2), p=10, blocks
[2 3 5], MV [-2,2], rate [-1,1], Plant=2.8, LastMove=0.85, r=1,
published Cost 0.0793): 2,619 cases, 7,500 elements, 7,500
mismatches before (all 7 built names absent) to 0 after.  Ten
undocumented candidate names were rejected.  Defects D1-D8 were
catalogued in fuzz486-fa.md; step 489 (ext_compat489) closed
D1, D2, D3, D5 and D8 and part of D4 (see compat489-fa.md), so
those pins are now plain tests.  D6 and D7 pins contradict the
MathWorks documentation (mv is a column vector; the first row
of v is the current measured disturbance) and the D4 remainder
(mpcmoveExplicit and friends) stay pinned as expectedFailure.
"""
import unittest

import numpy as np

import mr

NAMES = ("setmpcsignals mpcstate mpcmove mpcmoveopt "
         "mpcverbosity getoutdist getindist").split()
REJECTED = ("mpcMove mpcState setMPCSignals mpcMoveOpt getOutDist "
            "getInDist mpccontroller MPC mpcobject setmpcsignal "
            "mpcmoves").split()
BASE = ("plant=ss(0.8,0.5,0.25,0,2);obj=struct();"
        "obj.Model.Plant=plant;obj.Ts=2;")


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestMpc486(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_example(self):
        e = env(BASE + "obj.PredictionHorizon=10;"
                "obj.ControlHorizon=[2 3 5];"
                "obj.MV=struct('Min',-2,'Max',2,'RateMin',-1,"
                "'RateMax',1);xc=mpcstate(obj);xc.Plant=2.8;"
                "xc.LastMove=0.85;[u,info]=mpcmove(obj,xc,0.7,1);")
        self.assertAlmostEqual(arr(e, "u")[0, 0], 1.85, places=9)
        info = e["info"].data[0][0]
        self.assertAlmostEqual(info["Cost"][0, 0], 0.0793, places=4)
        self.assertEqual(info["QPCode"], "feasible")
        self.assertEqual(info["Uopt"].shape, (11, 1))
        self.assertEqual(info["Yopt"].shape, (11, 1))
        np.testing.assert_allclose(info["Topt"].ravel(),
                                   2 * np.arange(11))

    def test_signals_state_options(self):
        e = env("plant=ss(0.8,[0.5 0.1 0.2],0.25,[0 0 0],1);"
                "plant=setmpcsignals(plant,'MV',1,'MD',2,'UD',3);"
                "obj=struct();obj.Model.Plant=plant;obj.Ts=1;"
                "xc=mpcstate(obj);d=getoutdist(obj);"
                "di=getindist(obj);o=mpcmoveopt();o.MVMax=0.1;"
                "[u,info]=mpcmove(obj,xc,0,1,0,o);"
                "a=plant.InputGroup.ManipulatedVariables;"
                "b=plant.InputGroup.MeasuredDisturbances;"
                "c=plant.InputGroup.UnmeasuredDisturbances;")
        self.assertEqual([arr(e, k)[0, 0] for k in "abc"],
                         [1.0, 2.0, 3.0])
        self.assertLessEqual(arr(e, "u")[0, 0], 0.1 + 1e-9)
        self.assertEqual(e["d"].data[0][0]["A"][0, 0], 1.0)
        self.assertEqual(e["di"].data[0][0]["A"][0, 0], 1.0)
        xc = e["xc"].data[0][0]
        # step 489: mpcmove updates xc in place (handle);
        # Plant is the predicted next state 0.5*u
        self.assertAlmostEqual(xc["Plant"][0, 0], 0.05, places=9)
        self.assertAlmostEqual(xc["LastMove"][0, 0], 0.1, places=9)

    def test_verbosity_and_infeasible(self):
        e = env("a=mpcverbosity('off');b=mpcverbosity(a);" + BASE +
                "obj.MV=struct('Min',5,'Max',6,'RateMin',-0.1,"
                "'RateMax',0.1);xc=mpcstate(obj);"
                "[u,info]=mpcmove(obj,xc,0,1);")
        self.assertEqual(e["a"], "on")
        self.assertEqual(e["b"], "off")
        self.assertEqual(arr(e, "u")[0, 0], 0.0)
        info = e["info"].data[0][0]
        self.assertEqual(info["Iterations"][0, 0], -1.0)
        self.assertEqual(info["QPCode"], "infeasible")

    def test_invalid(self):
        for src in (
                "p=setmpcsignals(ss(0.8,[0.5 0.1],0.25,[0 0],1),"
                "'MV',1,'MD',1);",
                "p=setmpcsignals(ss(0.8,0.5,0.25,0,1),'MV',[]);",
                BASE + "xc=mpcstate(obj);[u,info]=mpcmove(obj,xc,0,"
                       "[1 2]);",
                BASE + "xc=mpcstate(obj);[u,info]=mpcmove(obj,xc,0,"
                       "1,1);",
                "o=mpcmoveopt(1);",
                "a=mpcverbosity('loud');"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1 closed in step 489: constructor dispatch by
    # argument count/type keeps the 9-argument phase-431 mpc
    def test_d1_constructor(self):
        e = env("plant=ss(0.8,0.5,0.25,0,2);obj=mpc(plant);"
                "x=obj.PredictionHorizon;")
        self.assertEqual(arr(e, "x")[0, 0], 10.0)

    # D2 closed in step 489: mpcmove updates xc in place
    def test_d2_handle(self):
        e = env(BASE + "xc=mpcstate(obj);u=mpcmove(obj,xc,0,1);"
                "x=xc.LastMove;")
        self.assertAlmostEqual(arr(e, "x")[0, 0],
                               arr(e, "u")[0, 0], places=9)

    # D3 closed in step 489: steady-state Kalman correction
    def test_d3_kalman(self):
        # estimator belongs to constructor objects; a hand-built
        # struct controller takes xc as given (custom estimation)
        e = env("plant=ss(0.8,0.5,0.25,0,2);obj=mpc(plant);"
                "xc=mpcstate(obj);"
                "[u1,i1]=mpcmove(obj,xc,0,1);"
                "xc2=mpcstate(obj);"
                "[u2,i2]=mpcmove(obj,xc2,5,1);")
        self.assertNotAlmostEqual(arr(e, "u1")[0, 0],
                                  arr(e, "u2")[0, 0], places=6)

    # D4: setoutdist/setindist/getEstimator/setEstimator/
    # mpcprops/mpcsimopt were built in step 489; review/
    # cloffset/mpcmoveAdaptive/mpcmoveMultiple/
    # mpcmoveExplicit remain absent
    @unittest.expectedFailure
    def test_d4_neighbours(self):
        e = env("x=exist('mpcmoveExplicit');")
        self.assertEqual(arr(e, "x")[0, 0], 5.0)

    # D5 closed in step 489: single-slack soft constraints;
    # with ECR=0.01 and the default ECR weight the violation
    # is tiny but positive
    def test_d5_soft(self):
        e = env(BASE + "obj.MV=struct('Min',-0.1,'Max',0.1,"
                "'MinECR',0.01,'MaxECR',0.01);xc=mpcstate(obj);"
                "[u,info]=mpcmove(obj,xc,0,10);")
        self.assertGreater(arr(e, "u")[0, 0], 0.1)

    # D6 rejected in step 489: MathWorks documents mv as a
    # column vector of length Nmv, so this row pin is wrong
    @unittest.expectedFailure
    def test_d6_orientation(self):
        e = env("plant=ss(0.8,[0.5 0.2],0.25,[0 0],1);"
                "obj=struct();obj.Model.Plant=plant;obj.Ts=1;"
                "xc=mpcstate(obj);u=mpcmove(obj,xc,0,1);"
                "x=size(u);")
        np.testing.assert_allclose(arr(e, "x"), [[1, 2]])

    # D7 rejected in step 489: MathWorks documents the first
    # row of v as current, so transition i uses v row i; this
    # pin asserts row i+1 instead
    @unittest.expectedFailure
    def test_d7_preview(self):
        e = env("plant=ss(0,[1 1],1,[0 0],1);"
                "plant=setmpcsignals(plant,'MV',1,'MD',2);"
                "obj=struct();obj.Model.Plant=plant;obj.Ts=1;"
                "obj.PredictionHorizon=1;obj.ControlHorizon=1;"
                "obj.Weights.MVRate=0;xc=mpcstate(obj);"
                "[u,info]=mpcmove(obj,xc,0,0,[10;0]);")
        self.assertAlmostEqual(arr(e, "u")[0, 0], 0.0, places=9)

    # D8 closed in step 489: bare mpcmoveopt and class
    def test_d8_bare(self):
        e = env("o=mpcmoveopt;x=class(o);")
        self.assertEqual(e["x"], "mpcmoveopt")


if __name__ == "__main__":
    unittest.main()
