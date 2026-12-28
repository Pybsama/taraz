import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 426 Mapping Toolbox geodesy fuzz (first
pass).

fuzz426_map.py: 294 cases, 5,910 elements, three seeds
(426426, 2718, 42) vs the documented MathWorks contract and
independent references (3-D vector great circles, RK4
geodesic-ODE integration with shooting, constant-azimuth
rhumb integration, exact unit definitions, quadrature
ellipsoid area/volume); 5,910 mismatched before, 81 after
adding the 27 missing documented names in ext_fuzz426.py
(builtins 3229 -> 3256).  Remaining catalogue D1-D3 in
fuzz426-fa.md is pinned here as expectedFailure.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("distance azimuth reckon antipode "
         "referenceEllipsoid wgs84Ellipsoid referenceSphere "
         "geoidheight egm96geoid deg2km km2deg deg2nm "
         "nm2deg deg2sm sm2deg rad2km km2rad rad2nm nm2rad "
         "rad2sm sm2rad km2nm nm2km km2sm sm2km nm2sm "
         "sm2nm").split()


class TestNewNames426(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_documented_examples(self):
        e = env("a=distance(40.71,-74.01,48.86,2.35);"
                "b=distance('rh',40.71,-74.01,48.86,2.35);"
                "c=azimuth(10,10,10,40);"
                "d=azimuth('rh',10,10,10,40);"
                "f=nm2deg(600);g=deg2km(360);"
                "h=deg2km(360,'mars');")
        self.assertAlmostEqual(e["a"][0, 0], 52.4971, delta=5e-5)
        self.assertAlmostEqual(e["b"][0, 0], 54.6718, delta=5e-5)
        self.assertAlmostEqual(e["c"][0, 0], 87.3360, delta=5e-5)
        self.assertAlmostEqual(e["d"][0, 0], 90.0)
        self.assertAlmostEqual(e["f"][0, 0], 9.9933, delta=5e-5)
        self.assertAlmostEqual(e["g"][0, 0], 4.0030e4, delta=1)
        self.assertAlmostEqual(e["h"][0, 0], 2.1300e4, delta=1)

    def test_reckon_documented(self):
        e = env("[la,lo]=reckon(51.5,0,nm2deg(600),315);"
                "w=wgs84Ellipsoid('nm');"
                "[la2,lo2]=reckon(51.5,0,600,315,w);")
        self.assertAlmostEqual(e["la"][0, 0], 57.8999,
                               delta=5e-5)
        self.assertAlmostEqual(e["lo"][0, 0], -13.3507,
                               delta=5e-5)
        self.assertAlmostEqual(e["la2"][0, 0], 57.8953,
                               delta=5e-5)
        self.assertAlmostEqual(e["lo2"][0, 0], -13.3015,
                               delta=5e-5)

    def test_ellipsoid_documented(self):
        e = env("w=wgs84Ellipsoid('m');"
                "a=distance(40.71,-74.01,48.86,2.35,w);"
                "w2=wgs84Ellipsoid('km');"
                "b=azimuth(48.155,11.4716,41.6427,-5.1327,w2);"
                "c=[w2.SemimajorAxis w2.SemiminorAxis "
                "w2.InverseFlattening w2.Eccentricity];")
        self.assertAlmostEqual(e["a"][0, 0], 5.8531e6, delta=100)
        self.assertAlmostEqual(e["b"][0, 0], 247.1825,
                               delta=5e-5)
        np.testing.assert_allclose(
            e["c"].ravel(),
            [6378.137, 6356.75231424518, 298.257223563,
             0.0818191908426215], rtol=1e-12)

    def test_conversions_exact(self):
        e = env("a=nm2km(1);b=sm2km(1);c=km2nm(1.852);"
                "d=deg2km(1);f=km2deg(deg2km(3.25));"
                "g=rad2km(1);h=deg2nm(1);")
        self.assertAlmostEqual(e["a"][0, 0], 1.852)
        self.assertAlmostEqual(e["b"][0, 0], 1.609344)
        self.assertAlmostEqual(e["c"][0, 0], 1.0)
        self.assertAlmostEqual(e["d"][0, 0],
                               math.pi / 180 * 6371)
        self.assertAlmostEqual(e["f"][0, 0], 3.25)
        self.assertAlmostEqual(e["g"][0, 0], 6371.0)
        # through the 6371 km sphere, not 60 nm per degree
        self.assertAlmostEqual(
            e["h"][0, 0], math.pi / 180 * 6371 / 1.852)

    def test_sphere_cardinal_and_pt_form(self):
        e = env("[d,a]=distance(0,0,0,90);"
                "[d2,a2]=distance([0 0;10 10],[90 0;10 40]);"
                "[la,lo]=antipode(43,15);")
        self.assertAlmostEqual(e["d"][0, 0], 90.0)
        self.assertAlmostEqual(e["a"][0, 0], 90.0)
        np.testing.assert_allclose(e["d2"].ravel(),
                                   [90.0, 29.53377922],
                                   atol=1e-7)
        self.assertAlmostEqual(e["la"][0, 0], -43.0)
        self.assertAlmostEqual(e["lo"][0, 0], -165.0)

    def test_radians_and_scalar_expansion(self):
        e = env("[d,a]=distance(0,0,0,pi/2,'radians');"
                "[d2,a2]=distance(0,0,[0;10],[90;90]);")
        self.assertAlmostEqual(e["d"][0, 0], math.pi / 2)
        self.assertAlmostEqual(e["a"][0, 0], math.pi / 2)
        self.assertEqual(e["d2"].shape, (2, 1))
        self.assertAlmostEqual(e["d2"][0, 0], 90.0)

    def test_ellipsoid_objects(self):
        e = env("u=referenceEllipsoid();"
                "a=[u.SemimajorAxis u.Eccentricity];"
                "s=referenceSphere('earth','km');"
                "b=[s.Radius s.MeanRadius];"
                "g=referenceEllipsoid('grs80');"
                "c=g.InverseFlattening;")
        np.testing.assert_allclose(e["a"].ravel(), [1.0, 0.0])
        np.testing.assert_allclose(e["b"].ravel(),
                                   [6371.0, 6371.0])
        self.assertAlmostEqual(e["c"][0, 0], 298.257222101)

    def test_reckon_distance_roundtrip_ellipsoid(self):
        e = env("w=wgs84Ellipsoid('km');"
                "[la,lo]=reckon(35.7,51.4,1234.5,67.8,w);"
                "[d,a]=distance(35.7,51.4,la,lo,w);")
        self.assertAlmostEqual(e["d"][0, 0], 1234.5, delta=1e-6)
        self.assertAlmostEqual(e["a"][0, 0], 67.8, delta=1e-7)

    def test_invalid(self):
        for src in ("x=distance(91,0,0,0);",
                    "x=distance('xx',0,0,0,0);",
                    "x=distance(0,0,1,1,'grads');",
                    "x=distance(0,0,1,1,[-6371 0]);",
                    "x=distance(0,0,1,1,[6371 1.5]);",
                    "x=distance([0 1],[0 1 2],[0 1],[0 1]);",
                    "[la,lo]=reckon(95,0,10,45);",
                    "x=deg2km(1,-6371);",
                    "x=deg2km(1,'pluto2');",
                    "x=nm2km(1,2);",
                    "e=referenceEllipsoid('bogus');",
                    "e=wgs84Ellipsoid('furlong');",
                    "x=egm96geoid([0 1],[0 1 2]);",
                    "x=geoidheight(0,0,'bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestCatalogue426(unittest.TestCase):
    def test_d1_egm96geoid_table(self):
        x = val("x=egm96geoid(27.988056,86.925278);")
        self.assertAlmostEqual(x[0, 0], -28.7444, delta=5e-5)

    def test_d1_geoidheight_table(self):
        x = val("x=geoidheight(26,-81);")
        self.assertAlmostEqual(x[0, 0], -26.25, delta=5e-5)

    def test_d2_body_radius_table(self):
        x = val("x=deg2km(360,'moon');")
        self.assertTrue(np.all(np.isfinite(x))
                        and np.all(x > 0))

    def test_d3_epsg_ellipsoid_table(self):
        x = val("e=referenceEllipsoid('clarke66');"
                "x=e.SemimajorAxis;")
        self.assertAlmostEqual(x[0, 0], 6378206.4)


if __name__ == "__main__":
    unittest.main()
