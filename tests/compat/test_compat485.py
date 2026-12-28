#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 485 (Lane 1): adjudication of D1-D8 in
fuzz482-fa.md against the official MathWorks pages read
2026-12-26 (articulatedSteeringKinematics, derivative,
bicycleKinematics, ackermannKinematics, unicycleKinematics,
Articulated Steering MPPI Controller, Simulate Different
Kinematic Models, Mobile Robot Kinematics Equations).

Closed: D1 articulatedSteeringKinematics (state
[x y thetaFront gamma], cmds [v gammaDot], FrontAxleOffset /
RearAxleOffset / VehicleSpeedRange / MaxSteeringAngleRate;
thetaDot=(v*sin(gamma)+Lr*gammaDot)/(Lf*cos(gamma)+Lr) from
the documented two-axle geometry with no lateral slip, v the
front-axle longitudinal speed; defaults 1/1/[-Inf Inf]/Inf are
a labelled family guess, the fetched page text did not carry
defaults), D2 class/isa/copy/method syntax/bare constructor
(struct-backed, marker + method-handle fields visible), D3
dependent/read-only property maintenance via the chained
assign hook, D5 single-command dim-by-1 column output (docs:
N-by-2 cmds -> dim-by-N stateDot).
Rejected pins, kept expectedFailure in test_fuzz482.py: D4
clamp (MaxSteeringAngle is documented as validating input;
only the articulated steering rate is documented as limited,
and that clamp is built), D6 unconstrained generalized inputs
(official example adds WheelSpeedRange as a wheel-speed
constraint on generalized inputs), D7 transposed multi input
(undocumented), D8 MaxSteeringAngle > pi/2 acceptance (no
witness; docs state only pi/2 -> MinTurningRadius 0).
"""
import math
import unittest

import numpy as np

import mr

MODELS = ("bicycleKinematics ackermannKinematics "
          "differentialDriveKinematics unicycleKinematics "
          "articulatedSteeringKinematics").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat485(unittest.TestCase):
    def test_d1_articulated(self):
        e = env("x=exist('articulatedSteeringKinematics');"
                "m=articulatedSteeringKinematics("
                "'FrontAxleOffset',2,'RearAxleOffset',1);"
                "sd=derivative(m,[0 0 0 pi/2],[3 0.5]);"
                "sd2=derivative(m,[0 0 pi/2 0],[2 0]);"
                "p=[m.FrontAxleOffset m.RearAxleOffset];")
        self.assertEqual(e["x"][0, 0], 5)
        # thetaDot=(3*sin(pi/2)+1*0.5)/(2*cos(pi/2)+1)=3.5
        np.testing.assert_allclose(arr(e, "sd"),
                                   [[3], [0], [3.5], [0.5]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "sd2"),
                                   [[0], [2], [0], [0]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "p"), [[2, 1]])
        # multi/broadcast: dim-by-N
        e = env("m=articulatedSteeringKinematics();"
                "sd=derivative(m,[0 0 0 0],[10 1;10 -1]);")
        # Lf=Lr=1 (labelled guess): thetaDot=(0+gammaDot)/2
        np.testing.assert_allclose(
            arr(e, "sd"),
            [[10, 10], [0, 0], [0.5, -0.5], [1, -1]],
            atol=1e-12)

    def test_d1_articulated_rate_clamp_and_invalid(self):
        # documented: rate beyond the maximum is limited
        e = env("m=articulatedSteeringKinematics("
                "'MaxSteeringAngleRate',0.25);"
                "sd=derivative(m,[0 0 0 0],[10 1]);"
                "sd2=derivative(m,[0 0 0 0],[10 -1]);")
        np.testing.assert_allclose(arr(e, "sd"),
                                   [[10], [0], [0.125], [0.25]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "sd2"),
                                   [[10], [0], [-0.125], [-0.25]],
                                   atol=1e-12)
        for src in (
                "m=articulatedSteeringKinematics('WheelBase',1);",
                "m=articulatedSteeringKinematics("
                "'FrontAxleOffset',0);",
                "m=articulatedSteeringKinematics("
                "'VehicleSpeedRange',[-1 2]);"
                "sd=derivative(m,[0 0 0 0],[3 0]);",
                "m=articulatedSteeringKinematics();"
                "sd=derivative(m,[0 0 0],[1 0]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d2_class_semantics(self):
        for cls in MODELS:
            e = env(f"m={cls};x=class(m);"
                    f"y=isa(m,'{cls}');z=isa(m,'struct');")
            self.assertEqual(e["x"], cls)
            self.assertTrue(bool(e["y"][0, 0]))
            self.assertFalse(bool(e["z"][0, 0]))
        e = env("m=bicycleKinematics;"
                "sd=m.derivative([0 0 0],[2 pi/4]);"
                "n=copy(m);n.WheelBase=4;"
                "a=m.WheelBase;b=n.MinTurningRadius;"
                "k=m.copy();k.WheelBase=9;c=m.WheelBase;")
        np.testing.assert_allclose(arr(e, "sd"), [[2], [0], [2]],
                                   atol=1e-12)
        # deep copy: original untouched
        np.testing.assert_allclose(
            [arr(e, k)[0, 0] for k in "abc"], [1, 4, 1])

    def test_d3_dependent_property(self):
        e = env("m=bicycleKinematics();m.WheelBase=4;"
                "x=m.MinTurningRadius;"
                "m.MaxSteeringAngle=pi/6;y=m.MinTurningRadius;"
                "n=m;n.WheelBase=2;z=m.WheelBase;")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 4.0)
        self.assertAlmostEqual(arr(e, "y")[0, 0],
                               4.0 / math.tan(math.pi / 6))
        # handle-like alias sees the assignment
        self.assertAlmostEqual(arr(e, "z")[0, 0], 2.0)
        for src in (
                "m=bicycleKinematics();m.MinTurningRadius=9;",
                "m=bicycleKinematics();m.WheelBase=-1;",
                "m=bicycleKinematics();m.Foo=1;",
                "m=bicycleKinematics();"
                "m.VehicleInputs='WheelSpeeds';",
                "m=ackermannKinematics();m.TrackWidth=1;",
                "m=articulatedSteeringKinematics();"
                "m.MaxSteeringAngleRate=-1;"):
            with self.assertRaises(mr.EvalError):
                env(src)
        # chained previous assign hook still works (step 453)
        e = env("a=audioFeatureExtractor();a.mfcc=true;"
                "x=a.FeatureVectorLength;")
        self.assertEqual(arr(e, "x")[0, 0], 13)

    def test_d4_error_not_clamp(self):
        for src in (
                "m=bicycleKinematics();"
                "sd=derivative(m,[0 0 0],[1 1]);",
                "m=bicycleKinematics('VehicleSpeedRange',"
                "[-1 2]);sd=derivative(m,[0 0 0],[3 0]);",
                "m=differentialDriveKinematics("
                "'WheelSpeedRange',[-5 5]);"
                "sd=derivative(m,[0 0 0],[6 0]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d5_column_output(self):
        e = env("m=bicycleKinematics();"
                "a=derivative(m,[0 0 0],[2 pi/4]);"
                "b=derivative(m,[0;0;0],[2 pi/4]);"
                "c=derivative(m,[0 0 0],[2;pi/4]);")
        for k in "abc":
            self.assertEqual(arr(e, k).shape, (3, 1))
            np.testing.assert_allclose(arr(e, k), [[2], [0], [2]],
                                       atol=1e-12)

    def test_d6_implied_constraint(self):
        for src in (
                "m=differentialDriveKinematics('VehicleInputs',"
                "'VehicleSpeedHeadingRate','WheelSpeedRange',"
                "[-5 5]);sd=derivative(m,[0 0 0],[10 0]);",
                "m=unicycleKinematics('VehicleInputs',"
                "'VehicleSpeedHeadingRate','WheelSpeedRange',"
                "[-5 5]);sd=derivative(m,[0 0 0],[10 0]);",
                "m=bicycleKinematics('VehicleInputs',"
                "'VehicleSpeedHeadingRate');"
                "sd=derivative(m,[0 0 0],[1 2]);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d7_transposed_rejected(self):
        with self.assertRaises(mr.EvalError):
            env("m=bicycleKinematics();"
                "sd=derivative(m,[0 1;0 1;0 0],[1 2;0 0]);")

    def test_d8_bound_kept(self):
        with self.assertRaises(mr.EvalError):
            env("m=bicycleKinematics('MaxSteeringAngle',2);")
        e = env("m=bicycleKinematics('MaxSteeringAngle',pi/2);"
                "x=m.MinTurningRadius;")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 0.0)

    def test_documented_example_and_help(self):
        e = env("model=bicycleKinematics;"
                "state=[0 0 0;1 1 0;2 2 0;3 3 0];"
                "control=[0.1 pi/10;1.0 pi/10;5.0 pi/10;"
                "9.0 pi/10];"
                "sd=model.derivative(state,control);")
        np.testing.assert_allclose(
            arr(e, "sd"),
            [[0.1000, 1.0000, 5.0000, 9.0000],
             [0, 0, 0, 0],
             [0.0325, 0.3249, 1.6246, 2.9243]], atol=5e-5)
        for name in MODELS + ["derivative"]:
            help_text = mr.BUILTIN_HELP[name]
            example = [ln for ln in help_text.splitlines()
                       if ln.startswith("مثال: ")][0][6:]
            env(example + ";")


if __name__ == "__main__":
    unittest.main()
