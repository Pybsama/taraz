import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 437 (Lane 1): Robotics defects D1-D3 of
fuzz434-fa.md.

D1: axang2tform/eul2tform/quat2tform/tform2axang/tform2quat/
tform2eul.  D2: rotx/roty/rotz (degrees).  D3: quaternion/
se3/so3 constructors with the documented creation forms and
the documented extraction functions compact/parts/euler/
eulerd/rotmat/rotvec/rotvecd (quaternion) and rotm/quat/eul/
axang/trvec/tform/xyzquat (se3/so3).

Witness: documented MathWorks contracts and worked examples
(tform2eul ZYX example, se3 euler+translation example,
quaternion parts examples, se3/so3/quaternion creation
syntax read this step) plus scipy.spatial.transform.Rotation
as the independent numeric reference.  Branch conventions
inherit ext_fuzz434 (scalar part of extracted quaternions
nonnegative, axang angle in [0, pi]); the documented
tform2eul 'ZYZ' example [0 -pi pi] for diag(1,-1,-1) is a
different proper-Euler gimbal branch than the scipy branch
pinned in step 434, so only rotation equivalence is pinned
here and the branch stays an honest remainder.
"""
import math
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

import mr


def env(src):
    return mr.run_source(src).env


NAMES = ("axang2tform eul2tform quat2tform tform2axang "
         "tform2quat tform2eul rotx roty rotz quaternion "
         "se3 so3 compact parts euler eulerd rotmat rotvec "
         "rotvecd rotm quat eul axang trvec tform "
         "xyzquat").split()


def rotm_of_quat_wxyz(q):
    q = np.asarray(q, dtype=float)
    return Rotation.from_quat(
        np.column_stack([q[:, 1:], q[:, :1]])).as_matrix()


class TestExist437(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))


class TestD1TformConversions(unittest.TestCase):
    def test_documented_tform2eul_example(self):
        e = env("t=[1 0 0 0.5;0 -1 0 5;0 0 -1 -1.2;"
                "0 0 0 1];a=tform2eul(t);"
                "b=tform2eul(t,'ZYZ');"
                "c=eul2rotm(b,'ZYZ');")
        np.testing.assert_allclose(
            e["a"], [[0, 0, math.pi]], atol=1e-12)
        # documented ZYZ branch is [0 -pi pi]; ours is the
        # step-434 scipy branch -- same rotation either way
        np.testing.assert_allclose(
            e["c"][:, :, 0], np.diag([1.0, -1, -1]),
            atol=1e-12)

    def test_against_scipy_random(self):
        rng = np.random.default_rng(437)
        eul = rng.uniform(-3, 3, (6, 3))
        eul[:, 1] = rng.uniform(-1.4, 1.4, 6)
        axang = np.column_stack([
            rng.normal(size=(6, 3)),
            rng.uniform(0.1, 3.0, 6)])
        axang[:, :3] /= np.linalg.norm(
            axang[:, :3], axis=1)[:, None]
        quat_xyzw = Rotation.random(6, random_state=437
                                    ).as_quat()
        quat = np.column_stack([quat_xyzw[:, 3],
                                quat_xyzw[:, :3]])
        mats = rotm_of_quat_wxyz(quat)
        tr = rng.normal(size=(6, 3))
        tform = np.zeros((4, 4, 6))
        tform[:3, :3] = np.moveaxis(mats, 0, 2)
        tform[:3, 3] = tr.T
        tform[3, 3] = 1
        # build inputs through the interpreter from literals
        def lit(a):
            rows = [" ".join(repr(float(v)) for v in row)
                    for row in np.atleast_2d(a)]
            return "[" + ";".join(rows) + "]"

        def lit3(a):
            pages = []
            for k in range(a.shape[2]):
                pages.append(lit(a[:, :, k]))
            return "cat(3," + ",".join(pages) + ")"

        e = env(f"te=eul2tform({lit(eul)});"
                f"ta=axang2tform({lit(axang)});"
                f"tq=quat2tform({lit(quat)});"
                f"ae=tform2eul({lit3(tform)});"
                f"aa=tform2axang({lit3(tform)});"
                f"aq=tform2quat({lit3(tform)});")
        ref_eul = Rotation.from_euler(
            "ZYX", eul).as_matrix()
        np.testing.assert_allclose(
            np.moveaxis(e["te"][:3, :3], 2, 0), ref_eul,
            atol=1e-12)
        np.testing.assert_allclose(e["te"][3, 3], np.ones(6))
        np.testing.assert_allclose(e["te"][:3, 3],
                                   np.zeros((3, 6)))
        ref_ax = Rotation.from_rotvec(
            axang[:, :3] * axang[:, 3:]).as_matrix()
        np.testing.assert_allclose(
            np.moveaxis(e["ta"][:3, :3], 2, 0), ref_ax,
            atol=1e-12)
        np.testing.assert_allclose(
            np.moveaxis(e["tq"][:3, :3], 2, 0), mats,
            atol=1e-12)
        np.testing.assert_allclose(
            Rotation.from_euler("ZYX", e["ae"]).as_matrix(),
            mats, atol=1e-12)
        np.testing.assert_allclose(
            Rotation.from_rotvec(
                e["aa"][:, :3] * e["aa"][:, 3:]).as_matrix(),
            mats, atol=1e-12)
        self.assertTrue(np.all(e["aa"][:, 3] >= 0))
        self.assertTrue(np.all(e["aa"][:, 3] <= math.pi))
        np.testing.assert_allclose(
            rotm_of_quat_wxyz(e["aq"]), mats, atol=1e-12)
        self.assertTrue(np.all(e["aq"][:, 0] >= 0))

    def test_sequences_and_roundtrip(self):
        e = env("a=eul2tform([0.3 0.5 -0.7],'ZYZ');"
                "b=tform2eul(a,'ZYZ');"
                "c=eul2tform([0.3 0.5 -0.7],'XYZ');"
                "d=tform2eul(c,'XYZ');"
                "f=tform2quat(quat2tform([0.5 0.5 0.5 0.5]));"
                "g=tform2axang(axang2tform([0 1 0 0.9]));")
        np.testing.assert_allclose(
            e["b"], [[0.3, 0.5, -0.7]], atol=1e-12)
        np.testing.assert_allclose(
            e["d"], [[0.3, 0.5, -0.7]], atol=1e-12)
        np.testing.assert_allclose(
            e["f"], [[0.5, 0.5, 0.5, 0.5]], atol=1e-12)
        np.testing.assert_allclose(
            e["g"], [[0, 1, 0, 0.9]], atol=1e-12)
        with self.assertRaises(mr.EvalError):
            env("x=eul2tform([0.1 0.2 0.3],'ZXY');")
        with self.assertRaises(mr.EvalError):
            env("x=tform2quat(eye(3));")


class TestD2AxisRotations(unittest.TestCase):
    def test_degrees_standard_matrices(self):
        e = env("a=rotx(90);b=roty(90);c=rotz(90);"
                "d=rotz(30);f=rotx(0);")
        np.testing.assert_allclose(
            e["a"], [[1, 0, 0], [0, 0, -1], [0, 1, 0]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["b"], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["c"], [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["d"], Rotation.from_euler(
                "z", 30, degrees=True).as_matrix(), atol=1e-12)
        np.testing.assert_allclose(e["f"], np.eye(3))
        # composition matches eul2rotm ZYX in degrees
        e2 = env("x=rotz(10)*roty(20)*rotx(30);"
                 "y=eul2rotm([10 20 30]*pi/180);")
        np.testing.assert_allclose(
            e2["x"], e2["y"][:, :, 0], atol=1e-12)

    def test_invalid(self):
        for src in ("x=rotx([10 20]);", "x=rotz('a');",
                    "x=roty();"):
            with self.assertRaises(mr.EvalError):
                env(src)


class TestD3Quaternion(unittest.TestCase):
    def test_parts_and_compact_documented(self):
        e = env("q=quaternion(1,2,3,4);a=compact(q);"
                "[w,x,y,z]=parts(q);"
                "q2=quaternion([1,5],[2,6],[3,7],[4,8]);"
                "b=compact(q2);"
                "q3=quaternion([1 2 3 4;5 6 7 8]);"
                "c=compact(q3);")
        np.testing.assert_allclose(e["a"], [[1, 2, 3, 4]])
        self.assertEqual(
            [e[k][0, 0] for k in "wxyz"], [1, 2, 3, 4])
        np.testing.assert_allclose(
            e["b"], [[1, 2, 3, 4], [5, 6, 7, 8]])
        np.testing.assert_allclose(
            e["c"], [[1, 2, 3, 4], [5, 6, 7, 8]])

    def test_creation_forms_against_scipy(self):
        e = env("q1=quaternion([0 0 pi/2],'rotvec');"
                "a=compact(q1);"
                "q2=quaternion([0 0 90],'rotvecd');"
                "b=compact(q2);"
                "q3=quaternion(rotz(90),'rotmat','point');"
                "c=compact(q3);"
                "q4=quaternion(rotz(90),'rotmat','frame');"
                "d=compact(q4);"
                "q5=quaternion([pi/2 0 0],'euler','ZYX',"
                "'point');f=compact(q5);"
                "q6=quaternion([90 0 0],'eulerd','ZYX',"
                "'frame');g=compact(q6);")
        s = math.sqrt(0.5)
        np.testing.assert_allclose(e["a"], [[s, 0, 0, s]],
                                   atol=1e-12)
        np.testing.assert_allclose(e["b"], [[s, 0, 0, s]],
                                   atol=1e-12)
        np.testing.assert_allclose(e["c"], [[s, 0, 0, s]],
                                   atol=1e-12)
        np.testing.assert_allclose(e["d"], [[s, 0, 0, -s]],
                                   atol=1e-12)
        np.testing.assert_allclose(e["f"], [[s, 0, 0, s]],
                                   atol=1e-12)
        # frame euler composition is q1*q2*q3 (= eul2quat),
        # point is the reverse product q3*q2*q1; both are
        # pinned by the documented rotmat worked example
        np.testing.assert_allclose(e["g"], [[s, 0, 0, s]],
                                   atol=1e-12)
        e2 = env("qp=quaternion([0,45,30],'eulerd','ZYX',"
                 "'point');a=compact(qp);"
                 "qf=quaternion([0,45,30],'eulerd','ZYX',"
                 "'frame');b=compact(qf);"
                 "c=rotmat(qp,'point');d=rotmat(qf,'frame');"
                 "f=euler(qp,'ZYX','point');"
                 "g=euler(qf,'ZYX','frame');")
        np.testing.assert_allclose(
            e2["a"], [[0.8924, 0.23912, 0.36964, 0.099046]],
            atol=5e-5)
        np.testing.assert_allclose(
            e2["b"], [[0.8924, 0.23912, 0.36964, -0.099046]],
            atol=5e-5)
        np.testing.assert_allclose(
            e2["c"][:, :, 0],
            [[0.7071, 0, 0.7071], [0.3536, 0.8660, -0.3536],
             [-0.6124, 0.5, 0.6124]], atol=5e-5)
        np.testing.assert_allclose(
            e2["d"][:, :, 0],
            [[0.7071, 0, -0.7071], [0.3536, 0.8660, 0.3536],
             [0.6124, -0.5, 0.6124]], atol=5e-5)
        np.testing.assert_allclose(
            e2["f"], [[0, math.pi / 4, math.pi / 6]],
            atol=1e-12)
        np.testing.assert_allclose(
            e2["g"], [[0, math.pi / 4, math.pi / 6]],
            atol=1e-12)

    def test_extraction_functions(self):
        e = env("q=quaternion([0.5 0.5 0.5 0.5]);"
                "a=rotmat(q,'point');b=rotmat(q,'frame');"
                "c=euler(q,'ZYX','point');"
                "d=eulerd(q,'ZYX','point');"
                "f=rotvec(q);g=rotvecd(q);")
        ref = rotm_of_quat_wxyz([[0.5, 0.5, 0.5, 0.5]])[0]
        np.testing.assert_allclose(e["a"][:, :, 0], ref,
                                   atol=1e-12)
        np.testing.assert_allclose(e["b"][:, :, 0], ref.T,
                                   atol=1e-12)
        # point euler angles compose as q3*q2*q1, so the
        # witness is the documented roundtrip, not an
        # intrinsic-ZYX reconstruction
        e2 = env("q=quaternion([0.5 0.5 0.5 0.5]);"
                 "a=compact(quaternion(euler(q,'ZYX','point'),"
                 "'euler','ZYX','point'));"
                 "b=compact(quaternion(euler(q,'ZYX','frame'),"
                 "'euler','ZYX','frame'));")
        np.testing.assert_allclose(
            e2["a"], [[0.5, 0.5, 0.5, 0.5]], atol=1e-12)
        np.testing.assert_allclose(
            e2["b"], [[0.5, 0.5, 0.5, 0.5]], atol=1e-12)
        np.testing.assert_allclose(
            Rotation.from_euler(
                "ZYX", env("q=quaternion([0.5 0.5 0.5 0.5]);"
                           "x=euler(q,'ZYX','frame');")["x"]
            ).as_matrix(), ref[None], atol=1e-12)
        np.testing.assert_allclose(
            e["d"], np.degrees(e["c"]), atol=1e-10)
        np.testing.assert_allclose(
            Rotation.from_rotvec(e["f"]).as_matrix(),
            ref[None], atol=1e-12)
        np.testing.assert_allclose(
            e["g"], np.degrees(e["f"]), atol=1e-10)

    def test_invalid(self):
        for src in ("x=quaternion([1 2 3]);",
                    "x=quaternion(1,2,3);",
                    "x=quaternion([0 0 1],'bogus');",
                    "x=compact([1 0 0 0]);"):
            with self.assertRaises(mr.EvalError):
                env(src)


class TestD3Se3So3(unittest.TestCase):
    def test_se3_documented_example(self):
        e = env("tf=se3([pi/2 0 pi/7],'eul','XYZ',[6 4 1]);"
                "a=tform(tf);b=trvec(tf);c=rotm(tf);")
        np.testing.assert_allclose(
            e["a"][:, :, 0],
            [[0.9010, -0.4339, 0, 6],
             [0, 0, -1, 4],
             [0.4339, 0.9010, 0, 1],
             [0, 0, 0, 1]], atol=5e-5)
        np.testing.assert_allclose(e["b"], [[6, 4, 1]])
        np.testing.assert_allclose(
            e["c"][:, :, 0], e["a"][:3, :3, 0])

    def test_se3_creation_forms(self):
        e = env("a=tform(se3());"
                "b=tform(se3(rotz(90)));"
                "c=tform(se3(rotz(90),[1 2 3]));"
                "d=tform(se3([1 2 3],'trvec'));"
                "f=tform(se3([0.7071 0.7071 0 0],'quat'));"
                "g=tform(se3(quaternion(1,0,0,0),[5 6 7]));"
                "h=tform(se3([0 1 0 pi/2],'axang'));"
                "i=tform(se3(pi/2,'roty'));"
                "j=tform(se3([1 2 3 1 0 0 0],'xyzquat'));"
                "k=tform(se3(eye(4)));")
        np.testing.assert_allclose(e["a"][:, :, 0], np.eye(4))
        np.testing.assert_allclose(
            e["b"][:3, :3, 0],
            [[0, -1, 0], [1, 0, 0], [0, 0, 1]], atol=1e-12)
        np.testing.assert_allclose(e["c"][:3, 3, 0], [1, 2, 3])
        np.testing.assert_allclose(e["d"][:3, 3, 0], [1, 2, 3])
        np.testing.assert_allclose(
            e["f"][:3, :3, 0],
            [[1, 0, 0], [0, 0, -1], [0, 1, 0]], atol=1e-4)
        np.testing.assert_allclose(e["g"][:3, 3, 0], [5, 6, 7])
        np.testing.assert_allclose(
            e["h"][:3, :3, 0],
            [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], atol=1e-12)
        np.testing.assert_allclose(e["i"], e["h"], atol=1e-12)
        np.testing.assert_allclose(e["j"][:3, 3, 0], [1, 2, 3])
        np.testing.assert_allclose(e["k"][:, :, 0], np.eye(4))

    def test_so3_creation_and_extraction(self):
        e = env("a=rotm(so3());"
                "b=rotm(so3(rotz(90)));"
                "c=rotm(so3([pi/2 0 0],'eul'));"
                "d=rotm(so3([1 0 0 0],'quat'));"
                "f=rotm(so3(quaternion(0,1,0,0)));"
                "g=rotm(so3([1 0 0 pi],'axang'));"
                "h=rotm(so3(pi,'rotx'));"
                "i=rotm(so3(se3(rotz(90),[1 2 3])));"
                "j=quat(so3(rotz(90)));"
                "k=eul(so3(rotz(90)));"
                "l=axang(so3(rotz(90)));")
        s = math.sqrt(0.5)
        np.testing.assert_allclose(e["a"][:, :, 0], np.eye(3))
        np.testing.assert_allclose(
            e["b"][:, :, 0],
            [[0, -1, 0], [1, 0, 0], [0, 0, 1]], atol=1e-12)
        np.testing.assert_allclose(e["c"], e["b"], atol=1e-12)
        np.testing.assert_allclose(e["d"][:, :, 0], np.eye(3))
        np.testing.assert_allclose(
            e["f"][:, :, 0], np.diag([1.0, -1, -1]),
            atol=1e-12)
        np.testing.assert_allclose(e["g"], e["f"], atol=1e-12)
        np.testing.assert_allclose(e["h"], e["f"], atol=1e-12)
        np.testing.assert_allclose(e["i"], e["b"], atol=1e-12)
        np.testing.assert_allclose(e["j"], [[s, 0, 0, s]],
                                   atol=1e-12)
        np.testing.assert_allclose(
            e["k"], [[math.pi / 2, 0, 0]], atol=1e-12)
        np.testing.assert_allclose(
            e["l"], [[0, 0, 1, math.pi / 2]], atol=1e-12)

    def test_se3_extraction_and_broadcast(self):
        e = env("tf=se3(cat(3,eye(3),rotz(90)),[1 2 3]);"
                "a=tform(tf);b=trvec(tf);c=xyzquat(tf);"
                "d=quat(tf);f=eul(tf);g=axang(tf);"
                "h=tform(se3(eye(3),[1 2 3;4 5 6]));")
        self.assertEqual(e["a"].shape, (4, 4, 2))
        np.testing.assert_allclose(
            e["b"], [[1, 2, 3], [1, 2, 3]])
        s = math.sqrt(0.5)
        np.testing.assert_allclose(
            e["c"], [[1, 2, 3, 1, 0, 0, 0],
                     [1, 2, 3, s, 0, 0, s]], atol=1e-12)
        np.testing.assert_allclose(
            e["d"], [[1, 0, 0, 0], [s, 0, 0, s]], atol=1e-12)
        np.testing.assert_allclose(
            e["f"], [[0, 0, 0], [math.pi / 2, 0, 0]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["g"], [[1, 0, 0, 0], [0, 0, 1, math.pi / 2]],
            atol=1e-12)
        self.assertEqual(e["h"].shape, (4, 4, 2))
        np.testing.assert_allclose(e["h"][:3, 3, 1], [4, 5, 6])

    def test_invalid(self):
        for src in ("x=se3(eye(5));",
                    "x=so3(eye(4,5));",
                    "x=se3([1 2],'trvec');",
                    "x=tform(so3());",
                    "x=trvec(so3());",
                    "x=rotm([1 0 0 0]);",
                    "x=se3([0.1 0.2 0.3],'bogus');"):
            with self.assertRaises(mr.EvalError):
                env(src)


if __name__ == "__main__":
    unittest.main()
