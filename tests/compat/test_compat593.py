#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 593 Mapping compatibility (D1-D8 of step 590).

Contracts verified against official MathWorks pages:
oblateSpheroid interrelated properties (SemimajorAxis scaling
preserves shape; SemiminorAxis/InverseFlattening/Eccentricity
reshape; Flattening, ThirdFlattening, MeanRadius, SurfaceArea
and Volume read-only; MeanRadius = (2a+b)/3; GRS 80 example
SemiminorAxis 6356752.31414036 and Eccentricity
0.0818191910428158), distdim body names (earth, sun, moon,
mercury, venus, mars, jupiter, saturn, uranus, neptune,
pluto; default radius 6371 km; ft is the U.S. survey foot),
validateLengthUnit standard-name table, earthRadius bare
call, stdm/meanm column-wise matrix behaviour with row-vector
outputs, newpole orientation documented as always 0, track1
complete rhumb track terminating at the poles.  Pins removed
from test_fuzz590.py: D1, D7, D8.  Pins kept there: D3, D6.
Remainders pinned here: D3 areaint anomaly, D5 southern
newpole orientation, D6 Indian foot 1962 definition, D1
referenceEllipsoid class protocol, D8 nargin('earthRadius').
"""
import contextlib
import io
import math
import unittest

import numpy as np

import mr

REJECTED = ("meridianfwd angledim sc2gc covmean covm varcovm "
            "geod2aut aut2geod trackPoints greatCircleTrack "
            "meanLatLon earthCircumference").split()
BODIES = ("earth sun moon mercury venus mars jupiter saturn "
          "uranus neptune pluto").split()


def env(src):
    return mr.run_source(src).env


def val(src, name="s"):
    return float(np.asarray(env(src)[name], dtype=float)
                 .ravel()[0])


class TestCompat593(unittest.TestCase):
    # ---------- D1 ----------
    def test_d1_grs80_documented_example(self):
        src = ("e=oblateSpheroid();"
               "e.SemimajorAxis=6378137;"
               "e.InverseFlattening=298.257222101;")
        self.assertAlmostEqual(
            val(src + "s=e.SemiminorAxis;"),
            6356752.31414036, delta=1e-5)
        self.assertAlmostEqual(
            val(src + "s=e.Eccentricity;"),
            0.0818191910428158, delta=1e-15)
        self.assertAlmostEqual(
            val(src + "s=e.MeanRadius;"),
            (2 * 6378137 + 6356752.31414036) / 3, delta=1e-5)

    def test_d1_setters_interrelated(self):
        # SemimajorAxis scales SemiminorAxis, shape preserved
        src = ("e=oblateSpheroid();e.Eccentricity=0.6;"
               "e.SemimajorAxis=10;")
        self.assertAlmostEqual(val(src + "s=e.SemiminorAxis;"),
                               8.0, delta=1e-12)
        self.assertAlmostEqual(val(src + "s=e.Eccentricity;"),
                               0.6, delta=1e-12)
        # SemiminorAxis reshapes
        src = ("e=oblateSpheroid();e.SemimajorAxis=5;"
               "e.SemiminorAxis=3;")
        self.assertAlmostEqual(val(src + "s=e.Eccentricity;"),
                               0.8, delta=1e-15)
        self.assertAlmostEqual(val(src + "s=e.Flattening;"),
                               0.4, delta=1e-15)
        self.assertAlmostEqual(
            val(src + "s=e.InverseFlattening;"), 2.5,
            delta=1e-12)
        self.assertAlmostEqual(
            val(src + "s=e.ThirdFlattening;"), 0.25,
            delta=1e-15)
        self.assertAlmostEqual(val(src + "s=e.Volume;"),
                               4 / 3 * math.pi * 25 * 3,
                               delta=1e-10)
        # sphere limit and disk limit
        self.assertTrue(math.isinf(val(
            "e=oblateSpheroid();e.InverseFlattening=Inf;"
            "s=e.InverseFlattening;")))
        self.assertAlmostEqual(val(
            "e=oblateSpheroid();e.Eccentricity=1;"
            "s=e.SurfaceArea;"), 2 * math.pi, delta=1e-12)

    def test_d1_protocol_and_value_semantics(self):
        self.assertEqual(env("e=oblateSpheroid();s=class(e);")
                         ["s"], "oblateSpheroid")
        self.assertEqual(val(
            "e=oblateSpheroid();s=isa(e,'oblateSpheroid');"),
            1.0)
        self.assertEqual(val(
            "e=oblateSpheroid();s=isa(e,'struct');"), 0.0)
        self.assertEqual(val("e=oblateSpheroid();s=isobject(e);"),
                         1.0)
        self.assertEqual(val(
            "e=oblateSpheroid();p=properties(e);s=length(p);"),
            9.0)
        self.assertEqual(val(
            "e=oblateSpheroid();s=isprop(e,'MeanRadius');"),
            1.0)
        self.assertEqual(val(
            "e=oblateSpheroid();[r,c]=size(e);s=r*10+c;"),
            11.0)
        self.assertEqual(val(
            "e=oblateSpheroid();s=get(e,'SemimajorAxis');"),
            1.0)
        self.assertAlmostEqual(val(
            "e=oblateSpheroid();"
            "e=set(e,'SemimajorAxis',5,'Eccentricity',0.6);"
            "s=e.SemiminorAxis;"), 4.0, delta=1e-12)
        self.assertAlmostEqual(val(
            "e=oblateSpheroid();"
            "e=setfield(e,'SemimajorAxis',7);"
            "s=e.SemiminorAxis;"), 7.0, delta=1e-12)
        # value class: alias is not written through
        self.assertEqual(val(
            "e=oblateSpheroid();f=e;f.SemimajorAxis=5;"
            "s=e.SemimajorAxis;"), 1.0)
        # other inputs still delegate
        self.assertEqual(env("s=class(struct('x',1));")["s"],
                         "struct")
        self.assertEqual(val("s=length([1 2 3]);"), 3.0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            env("e=oblateSpheroid();disp(e);")
        self.assertIn("oblateSpheroid with defining "
                      "properties:", buf.getvalue())

    def test_d1_invalid_setters(self):
        for src in (
                "e=oblateSpheroid();e.SemimajorAxis=0;",
                "e=oblateSpheroid();e.SemimajorAxis=-1;",
                "e=oblateSpheroid();e.SemiminorAxis=2;",
                "e=oblateSpheroid();e.InverseFlattening=0.5;",
                "e=oblateSpheroid();e.Eccentricity=1.1;",
                "e=oblateSpheroid();e.Flattening=0.1;",
                "e=oblateSpheroid();e.MeanRadius=2;",
                "e=oblateSpheroid();e.Bogus=2;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    @unittest.expectedFailure
    def test_d1_remainder_reference_ellipsoid_class(self):
        # referenceEllipsoid is a subclass of oblateSpheroid
        # in MATLAB; Taraz still returns a plain struct.
        self.assertEqual(
            env("e=referenceEllipsoid('wgs84');s=class(e);")
            ["s"], "referenceEllipsoid")

    # ---------- D2 ----------
    def test_d2_documented_counts_and_endpoints(self):
        e = env("[la,lo]=track2(0,0,0,10);")
        self.assertEqual(np.asarray(e["la"]).size, 100)
        self.assertAlmostEqual(
            float(np.asarray(e["lo"]).ravel()[-1]), 10.0,
            delta=1e-12)
        e = env("[la,lo]=track([0 0;0 10;10 10]);")
        # 30 points per segment, junction not duplicated
        self.assertEqual(np.asarray(e["la"]).size, 59)
        e = env("[la,lo]=scircle1(0,0,10);")
        la = np.asarray(e["la"], dtype=float).ravel()
        lo = np.asarray(e["lo"], dtype=float).ravel()
        self.assertEqual(la.size, 100)
        self.assertAlmostEqual(la[0], la[-1], delta=1e-12)
        self.assertAlmostEqual(lo[0], lo[-1], delta=1e-12)

    # ---------- D3 ----------
    def test_d3_areaint_rectangle_matches_areaquad(self):
        got = val("s=areaint([-1 -1 1 1 -1],[1 -1 -1 1 1],"
                  "wgs84Ellipsoid());")
        quad = val("s=areaquad(-1,-1,1,1,wgs84Ellipsoid());")
        # geodesic-edged rectangle vs lat/lon quadrangle:
        # close but not identical
        self.assertLess(abs(got - quad) / quad, 1e-3)

    @unittest.expectedFailure
    def test_d3_remainder_matlab_anomaly(self):
        got = val("s=areaint([-1 -1 1 1 -1],[1 -1 -1 1 1],"
                  "wgs84Ellipsoid());")
        self.assertAlmostEqual(got, 7.7333e10,
                               delta=7.7333e7)

    # ---------- D4 ----------
    def test_d4_matrix_columnwise(self):
        lat = "[0 10;0 20;0 30]"
        lon = "[0 0;10 0;20 0]"
        e = env(f"[la,lo]=meanm({lat},{lon});")
        self.assertEqual(np.asarray(e["la"]).shape, (1, 2))
        self.assertAlmostEqual(
            float(np.asarray(e["lo"]).ravel()[0]), 10.0,
            delta=1e-12)
        self.assertAlmostEqual(
            float(np.asarray(e["la"]).ravel()[1]), 20.0,
            delta=1e-12)
        e = env(f"m=meanm({lat},{lon});")
        self.assertEqual(np.asarray(e["m"]).shape, (1, 4))
        e = env(f"[la,lo]=stdm({lat},{lon});")
        self.assertEqual(np.asarray(e["la"]).shape, (1, 2))
        self.assertAlmostEqual(
            float(np.asarray(e["la"]).ravel()[1]), 10.0,
            delta=1e-12)
        e = env(f"s=stdist({lat},{lon});")
        self.assertEqual(np.asarray(e["s"]).shape, (1, 2))
        self.assertAlmostEqual(
            float(np.asarray(e["s"]).ravel()[0]), 20 / 3,
            delta=1e-12)

    def test_d4_stdist_ellipsoid_equator(self):
        # mean point (0,5); geodesic distances along the
        # equator are a * dLambda exactly
        got = val("s=stdist([0 0],[0 10],wgs84Ellipsoid());")
        want = 6378137.0 * math.radians(5.0)
        self.assertAlmostEqual(got, want, delta=1e-6 * want)

    # ---------- D5 ----------
    def test_d5_standard_unit_names(self):
        table = {
            "m": "meter", "cm": "centimeter",
            "mm": "millimeter", "microns": "micron",
            "km": "kilometer", "naut mi": "nautical mile",
            "international feet": "foot", "in": "inch",
            "yds": "yard", "international miles": "mile",
            "sf": "U.S. survey foot",
            "sm": "U.S. survey mile (statute mile)",
            "statute miles":
                "U.S. survey mile (statute mile)",
            "Clarkes foot": "Clarke's foot",
            "Clarke's feet": "Clarke's foot",
            "German legal meter": "German legal metre",
            "German legal metres": "German legal metre",
            "Indian foot": "Indian foot",
            "Indian feet": "Indian foot",
        }
        for given, want in table.items():
            got = env("s=validateLengthUnit('"
                      + given.replace("'", "''") + "');")["s"]
            self.assertEqual(got, want, given)
        # the full standard name is accepted back
        got = val("s=unitsratio('meter',"
                  "'U.S. survey mile (statute mile)');")
        self.assertAlmostEqual(got, 5280 * 1200 / 3937,
                               delta=1e-12)

    @unittest.expectedFailure
    def test_d5_remainder_newpole_southern_orientation(self):
        # Documented orientation is always 0; Taraz returns
        # 180 for a southern point so that rotatem still
        # places it at the new north pole.
        self.assertEqual(val("o=newpole(-60,10);s=o(3);"), 0.0)

    # ---------- D6 ----------
    def test_d6_special_unit_epsg_values(self):
        self.assertAlmostEqual(
            val("s=unitsratio('meter','Clarke''s foot');"),
            0.3047972654, delta=1e-15)
        self.assertAlmostEqual(
            val("s=unitsratio('meter','German legal metre');"),
            1.0000135965, delta=1e-15)
        self.assertAlmostEqual(
            val("s=unitsratio('meter','Indian foot');"),
            0.30479951024814694, delta=1e-17)

    @unittest.expectedFailure
    def test_d6_remainder_indian_foot_1962(self):
        got = val("s=unitsratio('meter','Indian foot');")
        self.assertAlmostEqual(got, 0.3047996, delta=1e-12)

    # ---------- D7 ----------
    def test_d7_distdim_all_bodies(self):
        for body in BODIES:
            got = val("s=distdim(1,'degrees','km','"
                      + body + "');")
            radius_km = val(
                f"e=referenceSphere('{body}');"
                "s=e.Radius/1000;")
            want = math.radians(1.0) * radius_km
            self.assertAlmostEqual(got, want,
                                   delta=1e-9 * want,
                                   msg=body)
        # case-insensitive, inverse direction, ignored when
        # both units are length units
        self.assertAlmostEqual(
            val("s=distdim(30.32335042,'km','degrees',"
                "'Moon');"), 1.0, delta=1e-7)
        self.assertAlmostEqual(
            val("s=distdim(100,'km','nm','moon');"),
            53.9957, delta=1e-4)
        with self.assertRaises(Exception):
            env("s=distdim(1,'degrees','km','ceres');")

    def test_d7_reference_ellipsoid_earth(self):
        self.assertEqual(
            val("e=referenceEllipsoid('earth');"
                "s=e.SemimajorAxis;"), 6378137.0)

    # ---------- D8 ----------
    def test_d8_bare_earth_radius(self):
        self.assertEqual(val("s=earthRadius;"), 6371000.0)
        self.assertEqual(val("s=earthRadius('km');"), 6371.0)

    @unittest.expectedFailure
    def test_d8_remainder_nargin_earth_radius(self):
        # Bare-call arity makes nargin report 0, not 1.
        self.assertEqual(val("s=nargin('earthRadius');"), 1.0)

    def test_d8_rsphere_curve_default_latitude(self):
        self.assertAlmostEqual(
            val("s=rsphere('curve',wgs84Ellipsoid('km'));"),
            val("s=rsphere('curve',wgs84Ellipsoid('km'),45);"),
            delta=1e-12)

    def test_d8_scircle2_tail(self):
        e = env("[la,lo]=scircle2(67,-135,55,-135,"
                "[30 120],'degrees',10);")
        self.assertEqual(np.asarray(e["la"]).size, 10)
        e = env("[la,lo]=scircle2(0,0,0,10,[],"
                "wgs84Ellipsoid('km'),'degrees',12);")
        self.assertEqual(np.asarray(e["la"]).size, 12)

    def test_d8_track1_complete_rhumb_poles(self):
        e = env("[la,lo]=track1('rh',0,0,45);")
        la = np.asarray(e["la"], dtype=float).ravel()
        self.assertEqual(la.size, 100)
        self.assertAlmostEqual(la[0], -90.0, delta=1e-9)
        self.assertAlmostEqual(la[-1], 90.0, delta=1e-9)

    def test_no_new_names(self):
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)


if __name__ == "__main__":
    unittest.main()
