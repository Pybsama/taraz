#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 482 mobile-robot kinematics fuzz (Lane 2).

Differential fuzz (three seeds 482482, 2718, 42) vs independent
analytic kinematic equations in fuzz_482.py (planar velocity via
complex exponential, heading rates from the documented MathWorks
relations) and the documented bicycle example (psi=pi/10):
39,348 comparison cases, 123,024 elements, 123,024 mismatches
before (all 5 built names absent) to 0 after. Eight undocumented
candidate names were rejected (bicycleModel, ackermannModel,
unicycleModel, differentialDriveModel, diffDriveKinematics,
bicycleKinematicsModel, ackermannKinematicsModel,
differentialDriveKinematicsModel). The documented neighbour
articulatedSteeringKinematics, struct-not-class representation,
dependent/read-only property maintenance and single-call
orientation were catalogued D1-D3 and D5 in fuzz482-fa.md and
closed in step 485 (ext_compat485.py, guard test_compat485.py);
their pins are removed here and single-call outputs are the
documented dim-by-1 column. Clamp-vs-error (D4),
implied-constraint validation (D6), transposed multi-command
input (D7) and the MaxSteeringAngle upper bound (D8) were
adjudicated against the MathWorks docs in step 485: the pins
below contradict or lack documentary witness and stay
expectedFailure (compat485-fa.md).
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("bicycleKinematics ackermannKinematics "
         "differentialDriveKinematics unicycleKinematics "
         "derivative").split()
REJECTED = ("bicycleModel ackermannModel unicycleModel "
            "differentialDriveModel diffDriveKinematics "
            "bicycleKinematicsModel ackermannKinematicsModel "
            "differentialDriveKinematicsModel").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestKinematics482(unittest.TestCase):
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

    def test_documented_bicycle_example(self):
        e = env("m=bicycleKinematics();"
                "sd=derivative(m,[0 0 0;1 1 0;2 2 0;3 3 0],"
                "[0.1 pi/10;1 pi/10;5 pi/10;9 pi/10]);")
        np.testing.assert_allclose(
            arr(e, "sd"),
            [[0.1000, 1.0000, 5.0000, 9.0000],
             [0, 0, 0, 0],
             [0.0325, 0.3249, 1.6246, 2.9243]], atol=5e-5)

    def test_models(self):
        e = env(
            "b=bicycleKinematics(WheelBase=2,MaxSteeringAngle=pi/4);"
            "sd1=derivative(b,[0 0 pi/2],[2 pi/4]);"
            "a=ackermannKinematics('WheelBase',2);"
            "sd2=derivative(a,[0 0 0 pi/4],[2 0.5]);"
            "d=differentialDriveKinematics('TrackWidth',0.5,"
            "'WheelRadius',0.1);"
            "sd3=derivative(d,[0 0 0],[-10 10]);"
            "u=unicycleKinematics('WheelRadius',0.1);"
            "sd4=derivative(u,[0 0 0],[10 pi/4]);"
            "x=[b.MinTurningRadius a.WheelBase d.TrackWidth "
            "u.WheelRadius];s=d.VehicleInputs;")
        # single command: documented dim-by-1 column (D5, step 485)
        np.testing.assert_allclose(arr(e, "sd1"),
                                   [[0], [2], [1]], atol=1e-12)
        np.testing.assert_allclose(arr(e, "sd2"),
                                   [[2], [0], [1], [0.5]],
                                   atol=1e-12)
        # spin in place: v=0, omega=0.1*20/0.5=4
        np.testing.assert_allclose(arr(e, "sd3"),
                                   [[0], [0], [4]], atol=1e-12)
        np.testing.assert_allclose(arr(e, "sd4"),
                                   [[1], [0], [math.pi / 4]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "x"), [[2, 2, 0.5, 0.1]])
        self.assertEqual(e["s"], "WheelSpeeds")

    def test_generalized_and_broadcast(self):
        e = env(
            "b=bicycleKinematics('VehicleInputs',"
            "'VehicleSpeedHeadingRate');"
            "sd1=derivative(b,[0 0 0],[2 0.5]);"
            "d=differentialDriveKinematics('VehicleInputs',"
            "'VehicleSpeedHeadingRate');"
            "sd2=derivative(d,[0 0 0;1 1 pi/2],[1 0]);"
            "sd3=derivative(b,[0 0 0],[1 0;-1 0]);")
        np.testing.assert_allclose(arr(e, "sd1"), [[2], [0], [0.5]])
        np.testing.assert_allclose(arr(e, "sd2"),
                                   [[1, 0], [0, 1], [0, 0]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "sd3"),
                                   [[1, -1], [0, 0], [0, 0]])

    def test_invalid(self):
        for src in (
                "m=bicycleKinematics('WheelBase',-1);",
                "m=bicycleKinematics('TrackWidth',1);",
                "m=ackermannKinematics('TrackWidth',1);",
                "m=ackermannKinematics('MaxSteeringAngle',1);",
                "m=ackermannKinematics('MaxSteeringRate',1);",
                "m=differentialDriveKinematics('VehicleInputs',"
                "'VehicleSpeedSteeringAngle');",
                "m=bicycleKinematics();sd=derivative(m,[0 0 0],"
                "[1 1]);",
                "m=bicycleKinematics('VehicleSpeedRange',[-1 2]);"
                "sd=derivative(m,[0 0 0],[3 0]);",
                "m=ackermannKinematics();sd=derivative(m,[0 0 0],"
                "[1 0]);",
                "sd=derivative([0 0 0],[0 0 0],[1 0]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D4: pin asserts clamping; docs say MaxSteeringAngle is
    # used to validate input, so error stays (step 485)
    @unittest.expectedFailure
    def test_d4_clamp_guess(self):
        e = env("m=bicycleKinematics();"
                "sd=derivative(m,[0 0 0],[1 1]);")
        np.testing.assert_allclose(
            arr(e, "sd"), [[1, 0, 1]], atol=1e-12)

    # D6: pin asserts unconstrained generalized command; the
    # official example adds WheelSpeedRange as a wheel-speed
    # constraint on generalized inputs, so error stays (485)
    @unittest.expectedFailure
    def test_d6_implied_constraint_guess(self):
        e = env("m=differentialDriveKinematics('VehicleInputs',"
                "'VehicleSpeedHeadingRate','WheelSpeedRange',"
                "[-5 5]);sd=derivative(m,[0 0 0],[10 0]);")
        np.testing.assert_allclose(arr(e, "sd"), [[10, 0, 0]])

    # D7: transposed multi-command input is undocumented
    # (docs: state N-by-dim, cmds N-by-2); pin stays (step 485)
    @unittest.expectedFailure
    def test_d7_transposed_multi(self):
        e = env("m=bicycleKinematics();"
                "sd=derivative(m,[0 1;0 1;0 0],[1 2;0 0]);")
        self.assertEqual(arr(e, "sd").shape, (3, 2))

    # D8: pin asserts MaxSteeringAngle > pi/2 is accepted;
    # docs state only pi/2 -> MinTurningRadius 0, acceptance
    # has no witness, bound stays (step 485)
    @unittest.expectedFailure
    def test_d8_max_steering_bound_guess(self):
        e = env("m=bicycleKinematics('MaxSteeringAngle',2);"
                "x=m.MaxSteeringAngle;")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 2.0)


if __name__ == "__main__":
    unittest.main()
