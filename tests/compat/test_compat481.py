#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 481 (Lane 1): D1-D9 of fuzz478-fa.md.

Verdicts against MathWorks docs read 2026-12-26 (3-D
Coordinate and Vector Transformations, ecefOffset,
lookAtSpheroid, geodetic2enu, aer2enu, ecef2geodetic,
utmzone, Create UTM Maps, utmgeoid, projfwd, defaultm,
lla2ecef, ecef2lla): D1 nine neighbours built (utmgeoid only
documented '47N', projections utm/tranmerc/mercator via
mstruct, rest explicit errors); D2 Norway/Svalbard UTM
exceptions applied; D3 geographic mean is spherical; D4
number-only zone limits stay [-80,84] and numeric queryZone
errors (char/string documented); D5 spheroid required;
D6 pole longitude 0; D7 only 'degrees'/'radians'; D8
negative slantRange errors (a distance); D9 vector origins.
Pins D4-D8 in test_fuzz478.py stay expectedFailure.
"""
import math
import unittest

import numpy as np

import mr

NEW = ("ecefOffset lookAtSpheroid utmgeoid mfwdtran minvtran "
       "projfwd projinv lla2ecef ecef2lla").split()
REWRITTEN = ("geodetic2enu ecef2enu geodetic2ned ecef2ned "
             "enu2geodetic ned2geodetic enu2ecef ned2ecef "
             "geodetic2aer ecef2aer aer2geodetic aer2ecef "
             "ecef2enuv enu2ecefv ecef2nedv ned2ecefv "
             "utmzone").split()
REJECTED = ("geo2utm utm2geo latlon2utm utm2latlon geodetic2utm "
            "utm2geodetic enu2ned ned2enu").split()
SPH = "s=wgs84Ellipsoid();"
MSTRUCT = ("m=struct('mapprojection','utm','zone','19T',"
           "'geoid',[6378137 0.0818191908426215]);")


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat481(unittest.TestCase):
    def test_exist_new_rewritten_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW + REWRITTEN))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NEW + REWRITTEN))],
            [5] * len(NEW + REWRITTEN))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_help_examples_run(self):
        for n in NEW + REWRITTEN:
            ex = [line for line in mr.BUILTIN_HELP[n].splitlines()
                  if line.startswith("مثال:")]
            self.assertTrue(ex, n)
            env(ex[0][len("مثال:"):].strip())

    def test_d1_ecef_offset_example(self):
        e = env(SPH + "[dx,dy,dz]=ecefOffset(s,48.8567,2.3508,80,"
                "25.7753,-80.2089,-25);d=norm([dx dy dz]);")
        np.testing.assert_allclose(
            [arr(e, "dx")[0, 0], arr(e, "dy")[0, 0],
             arr(e, "dz")[0, 0]],
            [-3.2236e6, -5.8359e6, -2.0235e6], rtol=2e-5)
        self.assertAlmostEqual(arr(e, "d")[0, 0], 6.9674e6,
                               delta=100.0)

    def test_d1_look_at_example_and_miss(self):
        e = env("s=wgs84Ellipsoid('km');"
                "[la,lo,r]=lookAtSpheroid(0,-100,35786,45,6,s);"
                "[la2,lo2,r2]=lookAtSpheroid(0,-100,35786,45,90,s);"
                "[la3,lo3,r3]=lookAtSpheroid(0,-100,0,45,0,s);")
        np.testing.assert_allclose(
            [arr(e, "la")[0, 0], arr(e, "lo")[0, 0]],
            [25.7991, -71.3039], atol=1e-4)
        self.assertAlmostEqual(arr(e, "r")[0, 0], 3.7328e4,
                               delta=1.0)
        self.assertTrue(math.isnan(arr(e, "la2")[0, 0]))
        self.assertTrue(math.isnan(arr(e, "lo2")[0, 0]))
        np.testing.assert_allclose(
            [arr(e, "la3")[0, 0], arr(e, "lo3")[0, 0],
             arr(e, "r3")[0, 0]], [0, -100, 0], atol=1e-9)

    def test_d1_lla_examples(self):
        e = env("p=lla2ecef([0 45 1000]);"
                "lla=ecef2lla([4510731 4510731 0]);"
                "p2=lla2ecef([0 45 1000;45 90 2000],'WGS84');"
                "back=ecef2lla(p2);")
        np.testing.assert_allclose(
            arr(e, "p"), [[4510731.0308, 4510731.0308, 0]],
            atol=1e-3)
        np.testing.assert_allclose(arr(e, "lla"),
                                   [[0, 45, 999.9564]], atol=1e-4)
        np.testing.assert_allclose(
            arr(e, "back"), [[0, 45, 1000], [45, 90, 2000]],
            atol=1e-6)

    def test_d1_utmgeoid_documented_only(self):
        e = env("[ell,names]=utmgeoid('47N');")
        np.testing.assert_allclose(
            arr(e, "ell"),
            [[6377.3, 0.081473], [6377.4, 0.081697]])
        self.assertIn("everest", str(e["names"]))
        self.assertIn("bessel", str(e["names"]))
        with self.assertRaises(mr.EvalError):
            env("[ell,names]=utmgeoid('19T');")

    def test_d1_projections_roundtrip(self):
        e = env(MSTRUCT +
                "[x,y]=mfwdtran(m,42.3013,-71.3782);"
                "[la,lo]=minvtran(m,x,y);"
                "[x2,y2]=projfwd(m,42.3013,-71.3782);"
                "[la2,lo2]=projinv(m,x2,y2);")
        np.testing.assert_allclose(arr(e, "x"), arr(e, "x2"))
        np.testing.assert_allclose(arr(e, "y"), arr(e, "y2"))
        # UTM zone 19 central meridian -69, false easting 500 km
        self.assertTrue(300000 < arr(e, "x")[0, 0] < 310000)
        self.assertTrue(4680000 < arr(e, "y")[0, 0] < 4695000)
        np.testing.assert_allclose(
            [arr(e, "la")[0, 0], arr(e, "lo")[0, 0]],
            [42.3013, -71.3782], atol=1e-9)
        np.testing.assert_allclose(
            [arr(e, "la2")[0, 0], arr(e, "lo2")[0, 0]],
            [42.3013, -71.3782], atol=1e-9)

    def test_d1_projection_unsupported_explicit(self):
        with self.assertRaises(mr.EvalError):
            env("m=struct('mapprojection','sinusoid');"
                "[x,y]=projfwd(m,0,0);")
        with self.assertRaises(mr.EvalError):
            env("[x,y]=projfwd(32619,42,-71);")

    def test_d2_utm_exceptions(self):
        e = env("z1=utmzone(78,10);z2=utmzone(60,5);"
                "z3=utmzone(60,2);z4=utmzone(78,40);"
                "z5=utmzone(42.3013,-71.3782);"
                "[a,b]=utmzone('32V');[a2,b2]=utmzone('33X');"
                "[a3,b3]=utmzone('31V');[a4,b4]=utmzone('37X');")
        self.assertEqual([e[k] for k in
                          ("z1", "z2", "z3", "z4", "z5")],
                         ["33X", "32V", "31V", "37X", "19T"])
        np.testing.assert_allclose(arr(e, "b"), [[3, 12]])
        np.testing.assert_allclose(arr(e, "b2"), [[9, 21]])
        np.testing.assert_allclose(arr(e, "b3"), [[0, 3]])
        np.testing.assert_allclose(arr(e, "b4"), [[33, 42]])
        with self.assertRaises(mr.EvalError):
            env("[a,b]=utmzone('32X');")

    def test_d3_spherical_mean(self):
        e = env("z=utmzone([0 0],[179 -179]);"
                "z2=utmzone([42 43],[-71 -72]);")
        self.assertEqual(e["z"], "60N")
        self.assertEqual(e["z2"], "19T")
        with self.assertRaises(mr.EvalError):
            env("z=utmzone([0 0],[0 180]);")

    def test_d4_number_only_limits(self):
        e = env("[a,b]=utmzone('19');[a2,b2]=utmzone('19F');")
        np.testing.assert_allclose(arr(e, "a"), [[-80, 84]])
        np.testing.assert_allclose(arr(e, "b"), [[-72, -66]])
        np.testing.assert_allclose(arr(e, "a2"), [[-56, -48]])
        with self.assertRaises(mr.EvalError):
            env("[a,b]=utmzone(19);")

    def test_d5_spheroid_required(self):
        with self.assertRaises(mr.EvalError):
            env("[xe,yn,zu]=geodetic2enu(0,0,0,0,0,0);")

    def test_d6_pole_longitude_zero(self):
        e = env("s=wgs84Ellipsoid('kilometer');"
                "[la,lo,h]=ecef2geodetic(s,0,0,6356.7523142);")
        np.testing.assert_allclose(
            [arr(e, "la")[0, 0], arr(e, "lo")[0, 0],
             arr(e, "h")[0, 0]], [90, 0, 0], atol=1e-6)

    def test_d7_angleunit_spelling(self):
        e = env(SPH + "[x,y,z]=geodetic2ecef(s,0,0,0,'degrees');")
        self.assertAlmostEqual(arr(e, "x")[0, 0], 6378137.0)
        with self.assertRaises(mr.EvalError):
            env(SPH + "[x,y,z]=geodetic2ecef(s,0,0,0,'degree');")

    def test_d8_negative_range_rejected(self):
        with self.assertRaises(mr.EvalError):
            env("[xe,yn,zu]=aer2enu(0,0,-1);")
        with self.assertRaises(mr.EvalError):
            env(SPH + "[la,lo,h]=aer2geodetic(0,0,-1,0,0,0,s);")

    def test_d9_vector_origin(self):
        e = env(SPH +
                "[xe,yn,zu]=geodetic2enu([0 1],[0 1],[0 0],"
                "[0 1],[0 1],[0 0],s);"
                "[la,lo,h]=enu2geodetic(xe,yn,zu,[0 1],[0 1],"
                "[0 0],s);"
                "[az,el,rg]=geodetic2aer([0 1],[1 2],[0 0],"
                "[0 1],[0 1],[0 0],s);")
        np.testing.assert_allclose(arr(e, "xe"), [[0, 0]],
                                   atol=1e-9)
        np.testing.assert_allclose(arr(e, "la"), [[0, 1]],
                                   atol=1e-10)
        np.testing.assert_allclose(arr(e, "lo"), [[0, 1]],
                                   atol=1e-10)
        self.assertTrue(np.all(arr(e, "rg") > 0))

    def test_d9_vector_rotation_origin(self):
        e = env("[u,v,w]=ecef2enuv([0 1],[1 0],[0 0],"
                "[0 0],[0 90]);"
                "[u2,v2,w2]=enu2ecefv(u,v,w,[0 0],[0 90]);")
        np.testing.assert_allclose(arr(e, "u"), [[1, -1]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "u2"), [[0, 1]],
                                   atol=1e-12)
        np.testing.assert_allclose(arr(e, "v2"), [[1, 0]],
                                   atol=1e-12)

    def test_scalar_origin_still_broadcasts(self):
        e = env(SPH + "[xe,yn,zu]=geodetic2enu([0 0],[1 2],"
                "[0 0],0,0,0,s);")
        self.assertEqual(arr(e, "xe").shape, (1, 2))
        self.assertTrue(arr(e, "xe")[0, 1]
                        > arr(e, "xe")[0, 0] > 0)


if __name__ == "__main__":
    unittest.main()
