#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 478 Mapping 3-D coordinate transform fuzz (Lane 2).

Differential fuzz (three seeds 478478, 2718, 42) vs independent
references in fuzz_478.py (ECEF by meridian-plane rotation, local
frames by east/north/up basis vectors, inverses by recovery of
known inputs, UTM by band table) and documented MathWorks
examples (Paris, utmzone 19T/47N/19F): 2,999 comparison cases,
70,907 elements, 70,907 mismatches before (all 23 built names
absent) to 0 after. Eight undocumented candidate names were
rejected (geo2utm, utm2geo, latlon2utm, utm2latlon, geodetic2utm,
utm2geodetic, enu2ned, ned2enu). Absent documented neighbours,
UTM Norway/Svalbard exceptions, the geographic-mean guess, the
number-only utmzone limits guess, spheroid omission, the pole
longitude contract, angleUnit spelling, negative-range
validation, and vector origins are catalogued D1-D9 in
fuzz478-fa.md and pinned here as expectedFailure.
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("geodetic2ecef ecef2geodetic geodetic2enu enu2geodetic "
         "geodetic2ned ned2geodetic geodetic2aer aer2geodetic "
         "ecef2enu enu2ecef ecef2ned ned2ecef ecef2aer aer2ecef "
         "aer2enu enu2aer aer2ned ned2aer ecef2enuv enu2ecefv "
         "ecef2nedv ned2ecefv utmzone").split()
REJECTED = ("geo2utm utm2geo latlon2utm utm2latlon geodetic2utm "
            "utm2geodetic enu2ned ned2enu").split()
NEIGHBOURS = ("ecefOffset lookAtSpheroid utmgeoid mfwdtran "
              "minvtran projfwd projinv lla2ecef ecef2lla").split()
SPH = "s=wgs84Ellipsoid('kilometer');"


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestGeo478(unittest.TestCase):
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

    def test_documented_examples(self):
        e = env(SPH + "[x,y,z]=geodetic2ecef(s,48.8562,2.3508,"
                "0.0674);[la,lo,h]=ecef2geodetic(s,x,y,z);"
                "z1=utmzone(42.3013,-71.3782);z2=utmzone(0,100);"
                "[ll,oo]=utmzone('19F');")
        np.testing.assert_allclose(
            [arr(e, "x")[0, 0], arr(e, "y")[0, 0], arr(e, "z")[0, 0]],
            [4201.0, 172.4603, 4780.1], rtol=2e-5)
        np.testing.assert_allclose(
            [arr(e, "la")[0, 0], arr(e, "lo")[0, 0],
             arr(e, "h")[0, 0]], [48.8562, 2.3508, 0.0674],
            atol=1e-9)
        self.assertEqual(e["z1"], "19T")
        self.assertEqual(e["z2"], "47N")
        np.testing.assert_allclose(arr(e, "ll"), [[-56, -48]])
        np.testing.assert_allclose(arr(e, "oo"), [[-72, -66]])

    def test_local_frames_and_aer(self):
        e = env(SPH + "[xe,yn,zu]=geodetic2enu(0,1,0,0,0,0,s);"
                "[xn,ye,zd]=geodetic2ned(0,1,0,0,0,0,s);"
                "[az,el,rg]=enu2aer(1,1,0);"
                "[xe2,yn2,zu2]=aer2enu(90,0,10);"
                "[la,lo,h]=enu2geodetic(xe,yn,zu,0,0,0,s);")
        # 1 degree east on the equator, wgs84 km
        self.assertAlmostEqual(arr(e, "xe")[0, 0],
                               6378.137 * math.sin(math.radians(1)),
                               places=9)
        self.assertAlmostEqual(arr(e, "yn")[0, 0], 0.0, places=12)
        np.testing.assert_allclose(arr(e, "xn"), arr(e, "yn"))
        np.testing.assert_allclose(arr(e, "ye"), arr(e, "xe"))
        np.testing.assert_allclose(arr(e, "zd"), -arr(e, "zu"))
        np.testing.assert_allclose(
            [arr(e, "az")[0, 0], arr(e, "el")[0, 0],
             arr(e, "rg")[0, 0]], [45, 0, math.sqrt(2)])
        np.testing.assert_allclose(
            [arr(e, "xe2")[0, 0], arr(e, "yn2")[0, 0],
             arr(e, "zu2")[0, 0]], [10, 0, 0], atol=1e-12)
        np.testing.assert_allclose(
            [arr(e, "la")[0, 0], arr(e, "lo")[0, 0],
             arr(e, "h")[0, 0]], [0, 1, 0], atol=1e-10)

    def test_vectors_and_radians(self):
        e = env(SPH + "[ue,vn,wu]=ecef2enuv(0,1,0,0,0);"
                "[u2,v2,w2]=enu2ecefv(ue,vn,wu,0,0);"
                "[x,y,z]=geodetic2ecef(s,0,pi/2,0,'radians');"
                "[x2,y2,z2]=geodetic2ecef(0,pi/2,0,s);")
        np.testing.assert_allclose(
            [arr(e, "ue")[0, 0], arr(e, "vn")[0, 0],
             arr(e, "wu")[0, 0]], [1, 0, 0], atol=1e-12)
        np.testing.assert_allclose(
            [arr(e, "u2")[0, 0], arr(e, "v2")[0, 0],
             arr(e, "w2")[0, 0]], [0, 1, 0], atol=1e-12)
        np.testing.assert_allclose(arr(e, "y"), [[6378.137]])
        np.testing.assert_allclose(arr(e, "y2"), arr(e, "y"))

    def test_invalid(self):
        for src in (SPH + "[x,y,z]=geodetic2ecef(s,91,0,0);",
                    SPH + "[la,lo,h]=ecef2geodetic(s,0,0,0);",
                    "[xe,yn,zu]=aer2enu(0,91,10);",
                    "[xe,yn,zu]=aer2enu(0,0,-1);",
                    "z=utmzone(85,0);",
                    "[a,b]=utmzone('19I');",
                    "[ue,vn,wu]=ecef2enuv(1,2,3,95,0);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1: documented neighbours still absent
    def test_d1_neighbours(self):  # closed step 481
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEIGHBOURS))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NEIGHBOURS))],
            [5] * len(NEIGHBOURS))

    # D2: UTM Norway/Svalbard zone exceptions are not applied
    # (78N 10E is zone 33X in standard UTM, 32X here)
    def test_d2_utm_exceptions(self):  # closed step 481
        e = env("z=utmzone(78,10);")
        self.assertEqual(e["z"], "33X")

    # D3: geographic mean of several points is an arithmetic
    # mean here; across the antimeridian that lands in 31N
    def test_d3_geographic_mean(self):  # closed step 481
        e = env("z=utmzone([0 0],[179 -179]);")
        self.assertNotEqual(e["z"], "31N")

    # D4: number-only utmzone limits are guessed as the full
    # [-80,84] band; this pin asserts a northern-hemisphere
    # reading, currently failing
    @unittest.expectedFailure
    def test_d4_number_only_limits(self):
        e = env("[a,b]=utmzone(19);")
        np.testing.assert_allclose(arr(e, "a"), [[0, 84]])

    # D5: omitting the spheroid (possible WGS84 default) is
    # not supported
    @unittest.expectedFailure
    def test_d5_spheroid_omitted(self):
        env("[xe,yn,zu]=geodetic2enu(0,0,0,0,0,0);")

    # D6: pole longitude contract is guessed as 0; this pin
    # asserts NaN, currently failing
    @unittest.expectedFailure
    def test_d6_pole_longitude(self):
        e = env(SPH + "[la,lo,h]=ecef2geodetic(s,0,0,"
                "6356.7523142);")
        self.assertTrue(math.isnan(arr(e, "lo")[0, 0]))

    # D7: angleUnit spelling variants ('degree') are rejected
    @unittest.expectedFailure
    def test_d7_angleunit_spelling(self):
        env(SPH + "[x,y,z]=geodetic2ecef(s,0,0,0,'degree');")

    # D8: negative slantRange validation is a guess; MATLAB
    # may accept it as a signed range
    @unittest.expectedFailure
    def test_d8_negative_range(self):
        env("[xe,yn,zu]=aer2enu(0,0,-1);")

    # D9: vector origins (lat0/lon0/h0 arrays) are rejected;
    # only scalar origins are implemented
    def test_d9_vector_origin(self):  # closed step 481
        env(SPH + "[xe,yn,zu]=geodetic2enu([0 1],[0 1],[0 0],"
            "[0 1],[0 1],[0 0],s);")


if __name__ == "__main__":
    unittest.main()
