import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 422 Aerospace Toolbox fuzz (first pass).

fuzz422_aero.py: 1,018 cases, 24,257 elements, three seeds
(422422, 2718, 42) vs the documented MathWorks contract and
independent closed-form references (exact unit definitions,
ISA/US76 layered atmosphere, WGS84 Somigliana normal gravity,
passive DCMs, Hamilton quaternion algebra scalar-first);
24,257 mismatched before, 39 after adding the 26 missing
documented names in ext_fuzz422.py (builtins 3203 -> 3229).
Catalogue D1-D2 was pinned here as expectedFailure until
step 425 closed both (ext_compat425.py, test_compat425.py);
the pins are removed and the cases now assert directly.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("convang convvel convacc convlength convmass convforce "
         "convtemp convpres convdensity convangvel convangacc "
         "atmosisa atmoscira gravitywgs84 machnumber airspeed "
         "dcm2angle angle2dcm quatmultiply quatinv quatconj "
         "quatnorm quatnormalize quatrotate quat2dcm "
         "dcm2quat").split()


class TestNewNames422(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_conversions_exact_definitions(self):
        e = env("a=convlength(1,'naut mi','m');"
                "b=convvel(1,'kts','m/s');"
                "c=convacc(1,'G''s','m/s^2');"
                "d=convmass(1,'slug','kg');"
                "f=convpres(1,'atm','Pa');"
                "g=convtemp(-40,'C','F');"
                "h=convang(1,'rev','deg');")
        self.assertAlmostEqual(e["a"][0, 0], 1852.0)
        self.assertAlmostEqual(e["b"][0, 0], 1852 / 3600)
        self.assertAlmostEqual(e["c"][0, 0], 9.80665)
        self.assertAlmostEqual(e["d"][0, 0],
                               4.4482216152605 / 0.3048)
        self.assertAlmostEqual(e["f"][0, 0], 101325.0)
        self.assertAlmostEqual(e["g"][0, 0], -40.0)
        self.assertAlmostEqual(e["h"][0, 0], 360.0)

    def test_atmosisa_documented_and_clipping(self):
        e = env("[t,a,p,r,n]=atmosisa(1000);"
                "[t2,a2,p2,r2]=atmosisa([-1000 30000]);"
                "[t3,a3,p3,r3]=atmosisa(20000,'extended',true);")
        self.assertAlmostEqual(e["t"][0, 0], 281.65, places=9)
        self.assertAlmostEqual(e["a"][0, 0], 336.4341, delta=5e-4)
        self.assertAlmostEqual(e["p"][0, 0], 8.9875e4, delta=5)
        self.assertAlmostEqual(e["r"][0, 0], 1.1116, delta=5e-4)
        # default range clips to [0, 20000]
        self.assertAlmostEqual(e["t2"][0, 0], 288.15, places=9)
        self.assertAlmostEqual(e["t2"][0, 1], 216.65, places=9)
        self.assertAlmostEqual(e["t3"][0, 0], 216.65, places=9)
        self.assertAlmostEqual(e["p3"][0, 0], 5475.0, delta=5)

    def test_gravitywgs84_anchors(self):
        e = env("a=gravitywgs84(0,0);b=gravitywgs84(0,90);"
                "c=gravitywgs84(5000,55,'TaylorSeries','Error');"
                "[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                "[0 0 0 0]);"
                "[gn2,gt2]=gravitywgs84(0,0,0,'Exact',[0 1 0 0]);")
        self.assertAlmostEqual(e["a"][0, 0], 9.7803253359,
                               places=9)
        self.assertAlmostEqual(e["b"][0, 0], 9.8321849378,
                               places=9)
        self.assertAlmostEqual(e["c"][0, 0], 9.7997, delta=5e-4)
        self.assertAlmostEqual(e["gn"][0, 0], 9.8031129,
                               delta=1e-6)
        # tangential (north) component: zero on the ellipsoid,
        # negative (southward) at height in the north
        self.assertLess(e["gt"][0, 0], 0)
        self.assertAlmostEqual(e["gt"][0, 0], -8.09e-6,
                               delta=5e-7)
        self.assertAlmostEqual(
            e["gn2"][0, 0],
            9.7803253359 + 7.292115e-5 ** 2 * 6378137.0,
            delta=1e-6)
        self.assertAlmostEqual(e["gt2"][0, 0], 0.0, places=12)

    def test_airspeed_machnumber_documented(self):
        e = env("a=airspeed([50 20 6;5 0.5 2]);"
                "b=machnumber([25.7222 10.2889 3.0867],"
                "[340.2941 295.0696]);"
                "c=machnumber([50 20 6;5 0.5 2],"
                "[661.4789 573.5694]);")
        np.testing.assert_allclose(e["a"].ravel(),
                                   [54.1849, 5.4083], atol=5e-4)
        np.testing.assert_allclose(e["b"].ravel(),
                                   [0.0819, 0.0945], atol=5e-4)
        np.testing.assert_allclose(e["c"].ravel(),
                                   [0.0819, 0.0094], atol=5e-4)

    def test_dcm_angle_roundtrip_all_sequences(self):
        for seq in ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXZ", "YXY",
                    "YZX", "YZY", "XYZ", "XYX", "XZY", "XZX"):
            proper = seq[0] == seq[2]
            a2 = 0.9 if proper else -0.4
            e = env(f"[a,b,c]=dcm2angle("
                    f"angle2dcm(0.3,{a2},-0.7,'{seq}'),'{seq}');")
            np.testing.assert_allclose(
                [e["a"][0, 0], e["b"][0, 0], e["c"][0, 0]],
                [0.3, a2, -0.7], atol=1e-12, err_msg=seq)

    def test_angle2dcm_passive_zyx(self):
        # yaw 90 deg passive: body x axis points along -y of
        # the reference frame, so DCM row 1 is [0 1 0]
        x = val("x=angle2dcm(pi/2,0,0);")
        np.testing.assert_allclose(
            x[:, :, 0], [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
            atol=1e-12)

    def test_quaternion_documented(self):
        e = env("a=quatnorm([.5 -.5 .5 0]);"
                "b=quatmultiply([1 0 1 0],[1 0.5 0.5 0.75]);"
                "c=quatmultiply([1 0 1 0]);"
                "d=quatrotate([1 0 1 0],[1 1 1;2 3 4]);"
                "f=quatinv([1 0 1 0]);"
                "g=dcm2quat([0 1 0;-1 0 0;0 0 1]);")
        self.assertAlmostEqual(e["a"][0, 0], 0.75)
        np.testing.assert_allclose(e["b"],
                                   [[0.5, 1.25, 1.5, 0.25]])
        np.testing.assert_allclose(e["c"], [[0, 0, 2, 0]])
        np.testing.assert_allclose(e["d"], [[-1, 1, 1],
                                            [-4, 3, 2]])
        np.testing.assert_allclose(e["f"], [[0.5, 0, -0.5, 0]])
        np.testing.assert_allclose(
            e["g"], [[math.sqrt(0.5), 0, 0, math.sqrt(0.5)]])

    def test_quat2dcm_orthonormal_and_inverse(self):
        e = env("d=quat2dcm([1 2 3 4]);q=dcm2quat(d);")
        d = e["d"][:, :, 0]
        np.testing.assert_allclose(d @ d.T, np.eye(3),
                                   atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(d), 1.0, places=12)
        q = np.array([1, 2, 3, 4], float)
        q /= np.linalg.norm(q)
        np.testing.assert_allclose(e["q"].ravel(), q, atol=1e-12)

    def test_invalid(self):
        for src in ("x=convang(1,'deg','bogus');",
                    "x=convacc(1,'G','m/s^2');",
                    "x=convtemp(1,'c','f');",
                    "[t,a]=atmosisa(90000,'extended',true,"
                    "'action','Error');",
                    "[t,p,z]=atmoscira(45,'Bogus',20000);",
                    "[t,p,z]=atmoscira(45,'GPHeight',20000,"
                    "'Monthly',13);",
                    "x=gravitywgs84(1000,91);",
                    "x=gravitywgs84(1000,45,20,'Bogus');",
                    "x=airspeed([1 2]);",
                    "x=machnumber([1 2 3],0);",
                    "x=angle2dcm(0.1,0.2,0.3,'ZZZ');",
                    "[a,b,c]=dcm2angle(eye(2));",
                    "x=quatinv([0 0 0 0]);",
                    "x=quatnormalize([0 0 0 0]);",
                    "x=quatrotate([1 0 0 0],[1 2]);",
                    "x=dcm2quat(eye(4));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCatalogue422(unittest.TestCase):
    def test_d1_atmoscira_table(self):
        e = env("[t,alt,zw]=atmoscira(45,'Pressure',101300);")
        self.assertAlmostEqual(e["t"][0, 0], 280.6, delta=5e-4)
        self.assertAlmostEqual(e["alt"][0, 0], -18.0, delta=5e-4)
        self.assertAlmostEqual(e["zw"][0, 0], 3.3, delta=5e-4)

    def test_d2_gravity_noatm(self):
        x = val("[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                "[1 0 0 0]);x=gn;")
        self.assertTrue(np.all(np.isfinite(x)))

    def test_d2_gravity_prec(self):
        x = val("[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                "[0 0 1 2451545]);x=gn;")
        self.assertTrue(np.all(np.isfinite(x)))


if __name__ == "__main__":
    unittest.main()
