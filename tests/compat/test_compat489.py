#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 489 MPC compatibility closures (Lane 1).

Closes D1 (mpc constructor dispatch, 9-argument phase-431 form
kept), D2 (handle update + class/isa), D3 (steady-state Kalman
estimator, Covariance, getEstimator/setEstimator), part of D4
(setoutdist/setindist/mpcprops/mpcsimopt), D5 (single-slack
soft constraints and ScaleFactor), and D8 (bare mpcmoveopt /
mpcverbosity, class identity) from fuzz486-fa.md, per the
MathWorks mpc/mpcmove/mpcprops/getEstimator/setEstimator/
mpcsimopt documentation read 2026-12-26.  D6/D7 pins contradict
the documentation and stay expectedFailure in test_fuzz486.py.
"""
import unittest

import numpy as np

import mr

BASE = "plant=ss(0.8,0.5,0.25,0,2);"


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat489(unittest.TestCase):
    def test_constructor_defaults_and_dispatch(self):
        e = env(BASE + "obj=mpc(plant);p=obj.PredictionHorizon;"
                "m=obj.ControlHorizon;ts=obj.Ts;c=class(obj);"
                "i=isa(obj,'mpc');w=obj.Weights.MVRate;"
                "o2=mpc(plant,[],15,[2 3]);p2=o2.PredictionHorizon;"
                "m2=o2.ControlHorizon;")
        self.assertEqual(arr(e, "p")[0, 0], 10.0)
        self.assertEqual(arr(e, "m")[0, 0], 2.0)
        self.assertEqual(arr(e, "ts")[0, 0], 2.0)
        self.assertEqual(e["c"], "mpc")
        self.assertTrue(bool(arr(e, "i")[0, 0]))
        self.assertAlmostEqual(arr(e, "w")[0, 0], 0.1)
        self.assertEqual(arr(e, "p2")[0, 0], 15.0)
        np.testing.assert_allclose(arr(e, "m2"), [[2, 3]])
        # nine numeric arguments keep the phase-431 meaning
        e = env("[U,X,info]=mpc([1 1;0 1],[0.5;1],[2;0],"
                "eye(2),0.1,10,-1,1,3);")
        self.assertEqual(arr(e, "U").shape, (3, 1))
        self.assertEqual(arr(e, "X").shape, (4, 2))

    def test_documented_example_via_constructor(self):
        e = env(BASE + "obj=mpc(plant,2,10,[2 3 5]);"
                "obj.MV=struct('Min',-2,'Max',2,'RateMin',-1,"
                "'RateMax',1);xc=mpcstate(obj);xc.Plant=2.8;"
                "xc.LastMove=0.85;[u,info]=mpcmove(obj,xc,0.7,1);")
        self.assertAlmostEqual(arr(e, "u")[0, 0], 1.85, places=9)
        self.assertAlmostEqual(
            e["info"].data[0][0]["Cost"][0, 0], 0.0793, places=4)

    def test_handle_update_and_class(self):
        e = env(BASE + "obj=mpc(plant);xc=mpcstate(obj);"
                "c1=class(xc);u=mpcmove(obj,xc,0,1);"
                "lm=xc.LastMove;pl=xc.Plant;")
        self.assertEqual(e["c1"], "mpcstate")
        self.assertAlmostEqual(arr(e, "lm")[0, 0],
                               arr(e, "u")[0, 0], places=9)
        # predicted next plant state A*0 + B*u
        self.assertAlmostEqual(arr(e, "pl")[0, 0],
                               0.5 * arr(e, "u")[0, 0], places=9)

    def test_kalman_estimator(self):
        e = env(BASE + "obj=mpc(plant);xc=mpcstate(obj);"
                "cov=xc.Covariance;[L,M]=getEstimator(obj);"
                "[u1,i1]=mpcmove(obj,xc,0,1);"
                "xc2=mpcstate(obj);[u2,i2]=mpcmove(obj,xc2,5,1);"
                "d=xc2.Disturbance;")
        self.assertEqual(arr(e, "cov").shape, (2, 2))
        # unit-variance integrator disturbance + unity noise:
        # M = [0; (sqrt(5)-1)/2], L = A*M
        np.testing.assert_allclose(
            arr(e, "M").ravel(), [0.0, 0.6180339887498949],
            atol=1e-9)
        np.testing.assert_allclose(arr(e, "L"), arr(e, "M"),
                                   atol=1e-9)
        self.assertNotAlmostEqual(arr(e, "u1")[0, 0],
                                  arr(e, "u2")[0, 0], places=6)
        # innovation 5 attributed to the disturbance state
        self.assertAlmostEqual(arr(e, "d")[0, 0],
                               5 * 0.6180339887498949, places=9)
        # custom estimation: no correction, empty Covariance
        e = env(BASE + "obj=mpc(plant);"
                "setEstimator(obj,'custom');xc=mpcstate(obj);"
                "cov=xc.Covariance;[u1,i1]=mpcmove(obj,xc,5,1);"
                "xc2=mpcstate(obj);[u2,i2]=mpcmove(obj,xc2,0,1);")
        self.assertEqual(arr(e, "cov").size, 0)
        self.assertAlmostEqual(arr(e, "u1")[0, 0],
                               arr(e, "u2")[0, 0], places=9)

    def test_neighbours(self):
        e = env(BASE + "obj=mpc(plant);"
                "setoutdist(obj,'model',ss(0.5,1,2,0,2));"
                "d=getoutdist(obj);a=d.A;"
                "setoutdist(obj,'default');d2=getoutdist(obj);"
                "a2=d2.A;s=mpcprops;o=mpcsimopt;c=class(o);"
                "x1=exist('setindist');x2=exist('getEstimator');"
                "x3=exist('mpcmoveExplicit');")
        self.assertEqual(arr(e, "a")[0, 0], 0.5)
        self.assertEqual(arr(e, "a2")[0, 0], 1.0)
        self.assertIn("PredictionHorizon", e["s"])
        self.assertEqual(e["c"], "mpcsimopt")
        self.assertEqual([arr(e, k)[0, 0]
                          for k in ("x1", "x2", "x3")],
                         [5.0, 5.0, 0.0])

    def test_soft_constraints_and_scale(self):
        e = env(BASE + "obj=mpc(plant);"
                "obj.MV=struct('Min',-0.1,'Max',0.1,"
                "'MinECR',1,'MaxECR',1);obj.Weights.ECR=0.01;"
                "xc=mpcstate(obj);[u,info]=mpcmove(obj,xc,0,10);"
                "sl=info.Slack;")
        self.assertGreater(arr(e, "u")[0, 0], 0.1)
        self.assertGreater(arr(e, "sl")[0, 0], 0.0)
        # hard bound (ECR 0) still binds
        e = env(BASE + "obj=mpc(plant);"
                "obj.MV=struct('Min',-0.1,'Max',0.1);"
                "xc=mpcstate(obj);[u,info]=mpcmove(obj,xc,0,10);")
        self.assertAlmostEqual(arr(e, "u")[0, 0], 0.1, places=9)
        # OV ScaleFactor 10 divides the OV weight by 10
        e = env(BASE + "o1=mpc(plant);x1=mpcstate(o1);"
                "[u1,i1]=mpcmove(o1,x1,0,1);"
                "o2=mpc(plant);o2.OV=struct('ScaleFactor',10);"
                "x2=mpcstate(o2);[u2,i2]=mpcmove(o2,x2,0,1);")
        self.assertLess(abs(arr(e, "u2")[0, 0]),
                        abs(arr(e, "u1")[0, 0]))

    def test_bare_forms(self):
        e = env("o=mpcmoveopt;x=class(o);i=isa(o,'mpcmoveopt');"
                "a=mpcverbosity;")
        self.assertEqual(e["x"], "mpcmoveopt")
        self.assertTrue(bool(arr(e, "i")[0, 0]))
        self.assertIn(e["a"], ("on", "off"))

    def test_invalid(self):
        for src in (BASE + "obj=mpc(plant,0);",
                    "obj=mpc(ss(0.8,0.5,0.25,1,2));",
                    BASE + "obj=mpc(plant,2,3,5);",
                    BASE + "obj=mpc(plant);setEstimator(obj,'x');",
                    BASE + "obj=mpc(plant);"
                           "setoutdist(obj,'model',1);"):
            with self.assertRaises(mr.EvalError):
                env(src)


if __name__ == "__main__":
    unittest.main()
