import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 429 (Lane 1): Mapping defects D1-D3 of
fuzz426-fa.md closed in ext_compat429.py.

Witnesses: fuzz426_map.py (81/5,910 mismatched before, all
in D1-D3); documented MathWorks examples (egm96geoid Everest
-28.7444 and Florida -26.254, geoidheight Florida -26.25
and the custom-grid pair -33.01/25.55, deg2km earth/mars
circumferences); EPSG registry values via PROJ
ellipsoid.sql (clarke66 a=6378206.4, bessel a=6377397.155);
NASA Planetary Fact Sheet volumetric mean radii and the
IAU 2015 nominal solar radius for the sphere table.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestD1Geoid429(unittest.TestCase):
    def test_documented_examples(self):
        e = env("a=egm96geoid(27.988056,86.925278);"
                "b=egm96geoid(26,-81);c=geoidheight(26,-81);"
                "d=geoidheight([39.3,33.4],[-77.2,36.5],"
                "'custom','geoidegm96grid','none');"
                "f=geoidheight(42.4,71);")
        self.assertAlmostEqual(e["a"][0, 0], -28.7444,
                               delta=5e-5)
        self.assertAlmostEqual(e["b"][0, 0], -26.254,
                               delta=1e-9)
        self.assertAlmostEqual(e["c"][0, 0], -26.25,
                               delta=1e-9)
        np.testing.assert_allclose(e["d"].ravel(),
                                   [-33.01, 25.55], atol=1e-9)
        self.assertAlmostEqual(e["f"][0, 0], -36.59,
                               delta=1e-9)

    def test_grid_nodes_and_poles(self):
        # mm grid nodes: north pole 13.606, south -29.534,
        # (0,0) 17.162; longitude periodic, pole wrap
        e = env("a=egm96geoid(90,0);b=egm96geoid(-90,123);"
                "c=egm96geoid(0,0);d=egm96geoid(0,360);"
                "f=egm96geoid(100,10);g=egm96geoid(80,190);")
        self.assertAlmostEqual(e["a"][0, 0], 13.606, delta=1e-9)
        self.assertAlmostEqual(e["b"][0, 0], -29.534,
                               delta=1e-9)
        self.assertAlmostEqual(e["c"][0, 0], 17.162, delta=1e-9)
        self.assertAlmostEqual(e["d"][0, 0], e["c"][0, 0],
                               delta=1e-9)
        self.assertAlmostEqual(e["f"][0, 0], e["g"][0, 0],
                               delta=1e-9)

    def test_array_and_broadcast(self):
        x = val("x=egm96geoid([26;27.988056],[-81;86.925278]);")
        np.testing.assert_allclose(
            x.ravel(), [-26.254, -28.7444], atol=5e-5)

    def test_invalid(self):
        for src in ("x=egm96geoid('a',0);",
                    "x=egm96geoid([0 1],[0 1 2]);",
                    "x=geoidheight(0,0,'bogus');",
                    "x=geoidheight(0,0,'EGM2008');",
                    "x=geoidheight(100,0,'Error');",
                    "x=geoidheight(0,0,'custom','nope.mat');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD2BodyRadii429(unittest.TestCase):
    RADII = {"sun": 695700.0, "moon": 1737.4,
             "mercury": 2439.7, "venus": 6051.8,
             "earth": 6371.0, "mars": 3390.0,
             "jupiter": 69911.0, "saturn": 58232.0,
             "uranus": 25362.0, "neptune": 24622.0,
             "pluto": 1188.3}

    def test_all_bodies_all_conversions(self):
        for body, r in self.RADII.items():
            e = env(f"a=deg2km(360,'{body}');"
                    f"b=km2deg(a,'{body}');"
                    f"c=rad2km(1,'{body}');"
                    f"s=referenceSphere('{body}','km');"
                    "d=s.Radius;")
            self.assertAlmostEqual(e["a"][0, 0],
                                   2 * math.pi * r, delta=1e-6)
            self.assertAlmostEqual(e["b"][0, 0], 360.0,
                                   delta=1e-9)
            self.assertAlmostEqual(e["c"][0, 0], r, delta=1e-9)
            self.assertAlmostEqual(e["d"][0, 0], r, delta=1e-9)

    def test_documented_examples_kept(self):
        e = env("a=deg2km(360);b=deg2km(360,'mars');"
                "c=nm2deg(600);")
        self.assertAlmostEqual(e["a"][0, 0], 4.0030e4, delta=1)
        self.assertAlmostEqual(e["b"][0, 0], 2.1300e4, delta=1)
        self.assertAlmostEqual(e["c"][0, 0], 9.9933, delta=5e-5)

    def test_invalid_body(self):
        for src in ("x=deg2km(1,'pluto2');",
                    "e=referenceSphere('bogus');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD3Epsg429(unittest.TestCase):
    def test_catalogue_pair(self):
        e = env("a=referenceEllipsoid('clarke66');"
                "x=[a.SemimajorAxis a.SemiminorAxis "
                "a.InverseFlattening a.Code];"
                "b=referenceEllipsoid('bessel');"
                "y=[b.SemimajorAxis b.InverseFlattening "
                "b.Code];")
        np.testing.assert_allclose(
            e["x"].ravel(),
            [6378206.4, 6356583.8,
             6378206.4 / (6378206.4 - 6356583.8), 7008],
            rtol=1e-12)
        np.testing.assert_allclose(
            e["y"].ravel(), [6377397.155, 299.1528128, 7004],
            rtol=1e-12)

    def test_named_subset(self):
        cases = {
            "airy1830": (6377563.396, 299.3249646),
            "airy1849": (6377340.189, 299.3249646),
            "clarke80": (6378249.145, 293.465),
            "everest": (6377276.345, 300.8017),
            "international": (6378388.0, 297.0),
            "krasovsky": (6378245.0, 298.3),
            "wgs72": (6378135.0, 298.26),
            "wgs60": (6378165.0, 298.3),
            "iau65": (6378160.0, 297.0),
            "wgs66": (6378145.0, 298.25),
            "iau68": (6378160.0, 298.247167427),
            "sphere": (6371000.0, math.inf),
            "grs80": (6378137.0, 298.257222101),
            "wgs84": (6378137.0, 298.257223563),
            "earth": (6378137.0, 298.257223563),
        }
        for name, (a, invf) in cases.items():
            e = env(f"s=referenceEllipsoid('{name}');"
                    "x=[s.SemimajorAxis s.InverseFlattening];")
            self.assertAlmostEqual(e["x"][0, 0], a, delta=1e-6,
                                   msg=name)
            if math.isinf(invf):
                self.assertTrue(math.isinf(e["x"][0, 1]), name)
            else:
                self.assertAlmostEqual(e["x"][0, 1], invf,
                                       delta=1e-9, msg=name)

    def test_all_epsg_codes_and_long_names(self):
        codes = [1024, 1025, 1026] \
            + [c for c in range(7001, 7023) if c != 7017] \
            + [7024, 7025, 7027, 7028, 7029, 7030, 7031, 7032,
               7033, 7034, 7035, 7036, 7041, 7042, 7043, 7044,
               7045, 7046, 7047, 7048, 7049, 7050, 7051, 7052,
               7053, 7054, 7055, 7056, 7057, 7058, 7059]
        self.assertEqual(len(codes), 55)
        src = "".join(
            f"s{i}=referenceEllipsoid({c});"
            f"a{i}=s{i}.SemimajorAxis;c{i}=s{i}.Code;"
            for i, c in enumerate(codes))
        e = env(src)
        for i, c in enumerate(codes):
            self.assertEqual(e[f"c{i}"][0, 0], c)
            # every EPSG ellipsoid is Earth-sized in metres,
            # including the Clarke's-foot / Indian-foot ones
            self.assertTrue(6.3e6 < e[f"a{i}"][0, 0] < 6.45e6,
                            (c, e[f"a{i}"][0, 0]))
        e = env("s=referenceEllipsoid('Clarke 1866');"
                "x=s.SemimajorAxis;"
                "t=referenceEllipsoid('WGS 84','km');"
                "y=t.SemimajorAxis;")
        self.assertAlmostEqual(e["x"][0, 0], 6378206.4)
        self.assertAlmostEqual(e["y"][0, 0], 6378.137)

    def test_planetary_ellipsoids(self):
        e = env("m=referenceEllipsoid('mars');"
                "x=[m.SemimajorAxis m.SemiminorAxis];"
                "j=referenceEllipsoid('jupiter');"
                "y=[j.SemimajorAxis j.SemiminorAxis];"
                "n=referenceEllipsoid('moon');"
                "z=[n.SemimajorAxis n.Eccentricity];")
        np.testing.assert_allclose(
            e["x"].ravel(), [3396190.0, 3376200.0])
        np.testing.assert_allclose(
            e["y"].ravel(), [71492000.0, 66854000.0])
        np.testing.assert_allclose(e["z"].ravel(),
                                   [1737400.0, 0.0])

    def test_units_and_invalid(self):
        e = env("s=referenceEllipsoid('bessel','km');"
                "x=s.SemimajorAxis;"
                "u=referenceEllipsoid();"
                "y=[u.SemimajorAxis u.Eccentricity];")
        self.assertAlmostEqual(e["x"][0, 0], 6377.397155)
        np.testing.assert_allclose(e["y"].ravel(), [1.0, 0.0])
        for src in ("e=referenceEllipsoid('bogus');",
                    "e=referenceEllipsoid(9999);",
                    "e=referenceEllipsoid('wgs84','furlong');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
