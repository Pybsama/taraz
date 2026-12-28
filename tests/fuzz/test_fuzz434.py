import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 434 Robotics rotation/transform fuzz
(first pass).

fuzz434_robot.py: 1,004 cases, 32,811 elements, three seeds
(434434, 2718, 42) vs the documented MathWorks contract
([w x y z] quaternions, axang n-by-4, eul n-by-3, rotm
3-by-3-by-n, tform 4-by-4-by-n and 2-D forms, worked
examples, sequence sets ZYX/ZYZ/XYZ and all 12 for quat2eul
since R2024b) and scipy.spatial.transform.Rotation as the
independent reference; 29,703 mismatched before (every
element of the 14 missing names; the pre-existing Aerospace
quaternion regression surface already passed), 0 after
adding the 14 names in ext_fuzz434.py (builtins 3290 ->
3304).  Catalogue D1-D3 of fuzz434-fa.md was pinned here as
expectedFailure and closed in step 437 (ext_compat437.py,
guard test_compat437.py); the pins are now plain tests.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("eul2rotm rotm2eul axang2rotm rotm2axang "
         "quat2rotm rotm2quat eul2quat quat2eul "
         "axang2quat quat2axang trvec2tform tform2trvec "
         "rotm2tform tform2rotm").split()


class TestNewNames434(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_documented_examples(self):
        e = env("a=axang2quat([1 0 0 pi/2]);"
                "b=axang2rotm([0 1 0 pi/2]);"
                "c=quat2axang([0.7071 0.7071 0 0]);"
                "d=rotm2axang([1 0 0;0 -1 0;0 0 -1]);"
                "f=trvec2tform([0.5 6 100]);")
        np.testing.assert_allclose(
            e["a"], [[0.7071, 0.7071, 0, 0]], atol=1e-4)
        np.testing.assert_allclose(
            e["b"][:, :, 0],
            [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], atol=1e-4)
        np.testing.assert_allclose(
            e["c"], [[1, 0, 0, 1.5708]], atol=1e-4)
        np.testing.assert_allclose(
            e["d"], [[1, 0, 0, 3.1416]], atol=1e-4)
        np.testing.assert_allclose(
            e["f"][:, :, 0],
            [[1, 0, 0, 0.5], [0, 1, 0, 6], [0, 0, 1, 100],
             [0, 0, 0, 1]], atol=1e-12)

    def test_euler_sequences_and_gimbal(self):
        e = env("a=eul2rotm([0.3 pi/2 0.7]);"
                "b=rotm2eul(a);"
                "c=eul2rotm([0.3 0 0.7],'ZYZ');"
                "d=rotm2eul(c,'ZYZ');"
                "f=quat2eul([1 0 0 0],'ZXY');")
        np.testing.assert_allclose(
            e["b"], [[-0.4, math.pi / 2, 0]], atol=1e-12)
        np.testing.assert_allclose(
            e["d"], [[1.0, 0, 0]], atol=1e-12)
        np.testing.assert_allclose(e["f"], [[0, 0, 0]],
                                   atol=1e-12)
        with self.assertRaises(mr.EvalError):
            env("x=eul2rotm([0.1 0.2 0.3],'ZXY');")

    def test_quat_axang_branches(self):
        e = env("a=rotm2quat([1 0 0;0 -1 0;0 0 -1]);"
                "b=quat2axang([1 0 0 0;-1 0 0 0;0 -1 0 0]);"
                "c=quat2rotm([2 0 0 0]);"
                "d=axang2quat([2 0 0 pi]);")
        np.testing.assert_allclose(e["a"], [[0, 1, 0, 0]],
                                   atol=1e-12)
        np.testing.assert_allclose(
            e["b"], [[1, 0, 0, 0], [1, 0, 0, 0],
                     [1, 0, 0, math.pi]], atol=1e-12)
        np.testing.assert_allclose(e["c"][:, :, 0], np.eye(3),
                                   atol=1e-12)
        np.testing.assert_allclose(e["d"], [[0, 1, 0, 0]],
                                   atol=1e-12)

    def test_tform_2d_and_3d(self):
        e = env("a=trvec2tform([1 2;3 4]);"
                "b=tform2trvec(a);"
                "c=rotm2tform([0 -1;1 0]);"
                "d=tform2rotm(c);"
                "f=tform2trvec(trvec2tform([5 6 7]));")
        self.assertEqual(e["a"].shape, (3, 3, 2))
        np.testing.assert_allclose(e["b"], [[1, 2], [3, 4]])
        np.testing.assert_allclose(
            e["d"][:, :, 0], [[0, -1], [1, 0]])
        np.testing.assert_allclose(e["f"], [[5, 6, 7]])

    def test_roundtrip_stack(self):
        e = env("e=[0.1 0.2 0.3;-0.5 0.4 1.0];"
                "r=eul2rotm(e);q=rotm2quat(r);"
                "r2=quat2rotm(q);a=rotm2axang(r);"
                "r3=axang2rotm(a);")
        np.testing.assert_allclose(e["r2"], e["r"], atol=1e-12)
        np.testing.assert_allclose(e["r3"], e["r"], atol=1e-12)

    def test_invalid_inputs(self):
        for src in ("x=eul2rotm([0.1 0.2]);",
                    "x=quat2rotm([0 0 0 0]);",
                    "x=axang2rotm([0 0 0 1]);",
                    "x=trvec2tform([1 2 3 4]);",
                    "x=tform2rotm(eye(5));",
                    "x=rotm2eul(eye(3),'YXZ');"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_d1_tform_conversions_missing(self):
        # D1 closed in step 437: the six tform conversions.
        names = ("axang2tform eul2tform quat2tform "
                 "tform2axang tform2quat tform2eul").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d2_axis_rotations_missing(self):
        # D2 closed in step 437: rotx/roty/rotz.
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(
                          ("rotx", "roty", "rotz")))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(3)],
                         [5] * 3)

    def test_d3_objects_missing(self):
        # D3 closed in step 437: quaternion/se3/so3.
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(
                          ("quaternion", "se3", "so3")))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(3)],
                         [5] * 3)


if __name__ == "__main__":
    unittest.main()
