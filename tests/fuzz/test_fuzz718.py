#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 718 Antenna Toolbox remainder (Lane 2).

Antenna core was built in step 514 and its defects handled
in step 517; "Antenna" in PHASES-fa.md appears only in
those steps and a step-649 mention, while the catalog
remainder stayed large.  Absence of all 24 names below
verified against mr.BUILTINS before building (total 5665
at the final check, moving with parallel lanes); this
file adds exactly 24.  Contracts and defaults from the
official MathWorks Antenna Toolbox reference pages:
rectangularArray Size [2 2] spacings 2 Lattice
'Rectangular'; circularArray NumElements 6 Radius 1;
conformalArray ElementPosition [0 0 0;0 0 0.15] Reference
'feed'; infiniteArray ScanAzimuth 0 ScanElevation 90;
patchMicrostripCircular/Elliptical/Triangular/Insetfed/
Enotch/Hnotch documented dimensions; dipoleCycloid;
dipoleHelixMultifilar and helixMultifilar with NumArms in
{2,4}; wireStack Name 'Dipole' FeedLocation [0 0 0]
FeedVoltage 1 FeedPhase 0; monopoleRadial and invertedL
with Height/1001<Width<Height/4; invertedLcoplanar and
invertedFcoplanar; reflector (0.2x0.2, Spacing 0.075,
Inf/zero ground plane documented), reflectorCorner
(0.2x0.4, CornerAngle 90), reflectorCylindrical with
Depth<=GroundPlaneLength/2; quadCustom (three directors,
DirectorSpacing 0.0423, ReflectorSpacing 0.0308,
BoomLength 0.18); bicone and monocone documented
defaults.  Seeded fuzz (three seeds) rewrites documented
properties with valid random values and compares every
numeric field against the documented default table below
(the independent reference).  Undocumented/wrong-case
names rejected and pinned.  Deviations D1-D8 in
fuzz718-fa.md; D1-D7 closed in step 721
(ext_compat721.py), D8 pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("rectangularArray circularArray conformalArray "
         "infiniteArray patchMicrostripCircular "
         "patchMicrostripElliptical "
         "patchMicrostripTriangular patchMicrostripInsetfed "
         "patchMicrostripEnotch patchMicrostripHnotch "
         "dipoleCycloid dipoleHelixMultifilar "
         "helixMultifilar wireStack monopoleRadial "
         "invertedL invertedLcoplanar invertedFcoplanar "
         "reflector reflectorCorner reflectorCylindrical "
         "quadCustom bicone monocone").split()
REJECTED = ("patchMicrostripENotch patchMicrostripHNotch "
            "logPeriodic RectangularArray circulararray "
            "Bicone Monocone quadcustom WireStack Reflector "
            "reflectorcorner dipolecycloid helixmultifilar "
            "monopoleRadials invertedlcoplanar pifaAntenna "
            "coneAngle2Size disconeAntenna arrayRectangular "
            "patchCircular microstripPatch antennaArray "
            "yagiQuad helixMultiFilar "
            "dipoleHelixMultiFilar").split()

# documented numeric defaults (MathWorks reference pages);
# Tilt/TiltAxis common tail included where documented.
_TILT = {"Tilt": [0.0], "TiltAxis": [1.0, 0.0, 0.0]}
DEFAULTS = {
    "rectangularArray": {
        "Size": [2, 2], "RowSpacing": 2, "ColumnSpacing": 2,
        "AmplitudeTaper": 1, "PhaseShift": 0, **_TILT},
    "circularArray": {
        "NumElements": 6, "Radius": 1, "AngleOffset": 0,
        "AmplitudeTaper": 1, "PhaseShift": 0, **_TILT},
    "conformalArray": {
        "ElementPosition": [[0, 0, 0], [0, 0, 0.15]],
        "AmplitudeTaper": 1, "PhaseShift": 0, **_TILT},
    "infiniteArray": {
        "ScanAzimuth": 0, "ScanElevation": 90,
        "RemoveGround": 0, **_TILT},
    "patchMicrostripCircular": {
        "Radius": 0.0798, "Height": 0.006,
        "GroundPlaneLength": 0.3, "GroundPlaneWidth": 0.3,
        "PatchCenterOffset": [0, 0],
        "FeedOffset": [-0.0525, 0], **_TILT},
    "patchMicrostripElliptical": {
        "MajorAxis": 0.03, "MinorAxis": 0.02,
        "Height": 0.0016, "GroundPlaneLength": 0.045,
        "GroundPlaneWidth": 0.045,
        "PatchCenterOffset": [0, 0],
        "FeedOffset": [0.0047, 0.0045], **_TILT},
    "patchMicrostripTriangular": {
        "Side": 0.0102, "Height": 0.0016,
        "GroundPlaneLength": 0.012, "GroundPlaneWidth": 0.012,
        "PatchCenterOffset": [0, 0],
        "FeedOffset": [0, 5.4173e-04],
        "FeedDiameter": 2.5e-04, **_TILT},
    "patchMicrostripInsetfed": {
        "Length": 0.03, "Width": 0.029, "Height": 0.0013,
        "PatchCenterOffset": [0, 0], "FeedOffset": [-0.03, 0],
        "StripLineWidth": 1e-03, "NotchLength": 0.008,
        "NotchWidth": 0.003, "GroundPlaneLength": 0.06,
        "GroundPlaneWidth": 0.06, **_TILT},
    "patchMicrostripEnotch": {
        "Length": 0.0172, "Width": 0.02, "Height": 0.0032,
        "NotchLength": 0.01, "NotchWidth": 1e-03,
        "CenterArmNotchLength": 0.0028,
        "CenterArmNotchWidth": 0.0062,
        "GroundPlaneLength": 0.025, "GroundPlaneWidth": 0.03,
        "PatchCenterOffset": [0, 0],
        "FeedOffset": [-0.0034, 0], "FeedDiameter": 0.0013,
        **_TILT},
    "patchMicrostripHnotch": {
        "Length": 0.029, "Width": 0.03, "NotchLength": 0.0065,
        "NotchWidth": 0.0076, "Height": 0.0016,
        "GroundPlaneLength": 0.0435, "GroundPlaneWidth": 0.045,
        "PatchCenterOffset": [0, 0],
        "FeedOffset": [-0.0025, -0.005],
        "FeedDiameter": 1e-03, **_TILT},
    "dipoleCycloid": {
        "Length": 1.22, "Width": 0.0508, "LoopRadius": 0.31,
        "Gap": 0.04, **_TILT},
    "dipoleHelixMultifilar": {
        "NumArms": 4, "Radius": 0.022, "Width": 1e-03,
        "Turns": 3, "Spacing": 0.035, "ShortEnds": 1,
        **_TILT},
    "helixMultifilar": {
        "NumArms": 4, "Radius": 0.022, "Width": 1e-03,
        "Turns": 3, "Spacing": 0.035, "ShortEnds": 0,
        "FeedStubHeight": 1e-03, "GroundPlaneRadius": 0.075,
        **_TILT},
    "wireStack": {
        "FeedLocation": [[0, 0, 0]], "FeedVoltage": [1],
        "FeedPhase": [0], **_TILT},
    "monopoleRadial": {
        "Height": 1, "Width": 0.1, "NumRadials": 12,
        "RadialWidth": 0.02, "RadialLength": 2.85,
        "RadialTilt": 0, **_TILT},
    "invertedL": {
        "Height": 0.014, "Width": 0.002, "Length": 0.031,
        "GroundPlaneLength": 0.1, "GroundPlaneWidth": 0.1,
        "FeedOffset": [0, 0], **_TILT},
    "invertedLcoplanar": {
        "RadiatorArmWidth": 0.002, "FeederArmWidth": 0.002,
        "Length": 0.035, "Height": 0.01,
        "GroundPlaneLength": 0.08, "GroundPlaneWidth": 0.07,
        "FeedOffset": 0, **_TILT},
    "invertedFcoplanar": {
        "RadiatorArmWidth": 0.004, "FeederArmWidth": 1e-03,
        "ShortingArmWidth": 0.004, "Height": 0.01,
        "LengthToOpenEnd": 0.035, "LengthToShortEnd": 0.01,
        "GroundPlaneLength": 0.08, "GroundPlaneWidth": 0.07,
        "FeedOffset": 0, **_TILT},
    "reflector": {
        "GroundPlaneLength": 0.2, "GroundPlaneWidth": 0.2,
        "Spacing": 0.075, "EnableProbeFeed": 0, **_TILT},
    "reflectorCorner": {
        "GroundPlaneLength": 0.2, "GroundPlaneWidth": 0.4,
        "CornerAngle": 90, "Spacing": 0.075, **_TILT},
    "reflectorCylindrical": {
        "GroundPlaneLength": 0.2, "GroundPlaneWidth": 0.2,
        "Spacing": 0.075, "Depth": 0.075,
        "EnableProbeFeed": 0, **_TILT},
    "quadCustom": {
        "DirectorSpacing": 0.0423, "ReflectorSpacing": 0.0308,
        "BoomLength": 0.18, "BoomWidth": 0.002,
        "BoomOffset": [0, 0.005, 0.045], **_TILT},
    "bicone": {
        "ConeHeight": 0.0215, "NarrowRadius": 0.0013,
        "BroadRadius": 0.0385, "FeedHeight": 5e-04,
        "FeedWidth": 1e-03, **_TILT},
    "monocone": {
        "Radii": [5e-04, 0.011, 0.011],
        "GroundPlaneRadius": 0.0325, "ConeHeight": 0.0115,
        "Height": 0.025, "FeedHeight": 5e-04,
        "FeedWidth": 5e-04, **_TILT},
}
TEXT_DEFAULTS = {
    "rectangularArray": {"Lattice": "Rectangular"},
    "conformalArray": {"Reference": "feed"},
    "dipoleHelixMultifilar": {"WindingDirection": "CCW",
                              "Conductor": "PEC"},
    "helixMultifilar": {"WindingDirection": "CCW",
                        "Substrate": "Air", "Conductor": "PEC"},
    "wireStack": {"Name": "Dipole"},
    "bicone": {"Conductor": "PEC"},
    "patchMicrostripCircular": {"Substrate": "Air"},
}


def env(src):
    return mr.run_source(src).env


def field(e, var, name):
    return e[var].data[0][0][name]


def lit(v):
    a = np.asarray(v, dtype=float)
    if a.ndim == 0:
        return repr(float(a))
    rows = [" ".join(repr(float(x)) for x in row)
            for row in np.atleast_2d(a)]
    return "[" + ";".join(rows) + "]"


def random_value(rng, name, fname, chosen):
    """Valid random value for a documented numeric field."""
    if fname == "Width" and name in ("monopoleRadial",
                                     "invertedL"):
        h = chosen.get("Height",
                       DEFAULTS[name]["Height"])
        return h * rng.uniform(0.01, 0.2)
    if fname == "Depth":
        gpl = chosen.get("GroundPlaneLength", 0.2)
        return rng.uniform(0.01, gpl / 2)
    if fname == "Height" and name == "monopoleRadial":
        # keep default Width=0.1 inside the documented band
        return rng.uniform(0.41, 2.0)
    if fname == "Height" and name == "invertedL":
        return rng.uniform(0.009, 0.5)
    if fname == "GroundPlaneLength" and \
            name == "reflectorCylindrical":
        # keep default Depth=0.075 <= GPL/2
        return rng.uniform(0.16, 0.5)
    if fname in ("NumArms",):
        return rng.choice([2, 4])
    if fname in ("NumElements", "NumRadials"):
        return rng.randint(1, 24)
    if fname in ("ShortEnds", "RemoveGround",
                 "EnableProbeFeed"):
        return rng.choice([0, 1])
    if fname == "Size":
        return [rng.randint(1, 6), rng.randint(1, 6)]
    if fname == "FeedOffset" and name in (
            "invertedLcoplanar", "invertedFcoplanar"):
        return rng.uniform(-0.05, 0.05)
    if fname in ("FeedOffset", "PatchCenterOffset"):
        return [rng.uniform(-0.05, 0.05) for _ in range(2)]
    if fname == "BoomOffset":
        return [rng.uniform(-0.05, 0.05) for _ in range(3)]
    if fname == "Radii":
        return [rng.uniform(1e-04, 0.05) for _ in range(3)]
    if fname == "Side":
        return rng.uniform(0.005, 0.05)
    if fname in ("ConeHeight", "NarrowRadius", "BroadRadius",
                 "Radius") and name in ("bicone",
                                        "helixMultifilar"):
        if rng.random() < 0.5:
            return [rng.uniform(1e-03, 0.06)
                    for _ in range(2)]
        return rng.uniform(1e-03, 0.06)
    if fname in ("AngleOffset", "RadialTilt", "CornerAngle",
                 "ScanAzimuth", "ScanElevation", "PhaseShift"):
        return rng.uniform(-90, 180)
    if fname in ("AmplitudeTaper", "FeedVoltage",
                 "FeedPhase"):
        return rng.uniform(0.1, 2)
    if fname == "FeedLocation":
        return [[rng.uniform(-0.1, 0.1) for _ in range(3)]]
    if fname == "ElementPosition":
        return [[rng.uniform(-0.1, 0.1) for _ in range(3)]
                for _ in range(2)]
    if fname == "Tilt":
        return [rng.uniform(-90, 90)]
    if fname == "TiltAxis":
        return [rng.uniform(-1, 1) for _ in range(3)]
    return rng.uniform(1e-04, 0.5)


class TestFuzz718(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 25)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # rectangularArray documented bowtie example values
        e = env("a=rectangularArray('Element',"
                "bowtieTriangular('Length',0.05),"
                "'RowSpacing',0.18,'ColumnSpacing',0.18);"
                " s=a.Size;")
        np.testing.assert_allclose(
            np.asarray(field(e, "a", "Size"), float).ravel(),
            [2, 2])
        self.assertEqual(field(e, "a", "Lattice"),
                         "Rectangular")
        # reflector documented infinite-ground example
        e = env("a=reflector('GroundPlaneLength',inf,"
                "'GroundPlaneWidth',0.25,'Spacing',0.075);"
                " s=a.Spacing;")
        self.assertTrue(np.isinf(
            field(e, "a", "GroundPlaneLength")[0, 0]))
        np.testing.assert_allclose(
            field(e, "a", "GroundPlaneWidth").ravel(), [0.25])
        # reflector defaults with exciter only (documented)
        e = env("a=reflector('Exciter',dipole()); s=1;")
        np.testing.assert_allclose(
            [field(e, "a", "GroundPlaneLength")[0, 0],
             field(e, "a", "GroundPlaneWidth")[0, 0],
             field(e, "a", "Spacing")[0, 0],
             field(e, "a", "EnableProbeFeed")[0, 0]],
            [0.2, 0.2, 0.075, 0])
        # quadCustom documented default display
        e = env("a=quadCustom(); s=numel(a.Director);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [3])
        np.testing.assert_allclose(
            [field(e, "a", "DirectorSpacing")[0, 0],
             field(e, "a", "ReflectorSpacing")[0, 0],
             field(e, "a", "BoomLength")[0, 0],
             field(e, "a", "BoomWidth")[0, 0]],
            [0.0423, 0.0308, 0.18, 0.002])
        np.testing.assert_allclose(
            field(e, "a", "BoomOffset").ravel(),
            [0, 0.005, 0.045])
        # bicone documented default + asymmetric example
        e = env("a=bicone(); s=a.ConeHeight;")
        np.testing.assert_allclose(
            [field(e, "a", "ConeHeight")[0, 0],
             field(e, "a", "NarrowRadius")[0, 0],
             field(e, "a", "BroadRadius")[0, 0],
             field(e, "a", "FeedHeight")[0, 0],
             field(e, "a", "FeedWidth")[0, 0]],
            [0.0215, 0.0013, 0.0385, 5e-04, 1e-03])
        e = env("a=bicone('NarrowRadius',[2e-3 4e-3],"
                "'BroadRadius',[44.7e-3 60e-3],"
                "'ConeHeight',[33.7e-3 40e-3],"
                "'FeedHeight',1e-3,'FeedWidth',2e-3); s=1;")
        np.testing.assert_allclose(
            field(e, "a", "ConeHeight").ravel(),
            [0.0337, 0.04])
        # monocone documented default display
        e = env("a=monocone(); s=a.Height;")
        np.testing.assert_allclose(
            field(e, "a", "Radii").ravel(),
            [5e-04, 0.011, 0.011])
        np.testing.assert_allclose(
            [field(e, "a", "GroundPlaneRadius")[0, 0],
             field(e, "a", "ConeHeight")[0, 0],
             field(e, "a", "Height")[0, 0]],
            [0.0325, 0.0115, 0.025])
        # wireStack documented default display
        e = env("a=wireStack(); s=a.FeedVoltage;")
        self.assertEqual(field(e, "a", "Name"), "Dipole")
        np.testing.assert_allclose(
            field(e, "a", "FeedLocation").ravel(), [0, 0, 0])
        # invertedLcoplanar documented example
        e = env("a=invertedLcoplanar('Length',50e-3,"
                "'Height',14e-3,'GroundPlaneLength',100e-3,"
                "'GroundPlaneWidth',100e-3); s=a.Length;")
        np.testing.assert_allclose(
            [field(e, "a", "Length")[0, 0],
             field(e, "a", "Height")[0, 0],
             field(e, "a", "FeedOffset")[0, 0]],
            [0.05, 0.014, 0])
        # validation errors
        for src in (
                "a=helixMultifilar('NumArms',3); s=1;",
                "a=dipoleHelixMultifilar('NumArms',6); s=1;",
                "a=reflectorCylindrical('Depth',0.15); s=1;",
                "a=monopoleRadial('Width',0.5); s=1;",
                "a=invertedL('Width',0.01); s=1;",
                "a=bicone('ConeHeight',-1); s=1;",
                "a=rectangularArray('Size',[2.5 2]); s=1;",
                "a=conformalArray('Reference','middle'); s=1;",
                "a=quadCustom('Director',dipole()); s=1;",
                "a=bicone('Bogus',1); s=1;",
                "a=circularArray('NumElements',0); s=1;",
                "a=infiniteArray('RemoveGround',2); s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (718, 1718, 2718):
            rng = random.Random(seed)
            for case in range(120):
                picks = [NAMES[(case * 4 + k) % len(NAMES)]
                         for k in range(4)]
                src_parts = []
                expected = []
                for j, name in enumerate(picks):
                    fields = list(DEFAULTS[name])
                    rng.shuffle(fields)
                    chosen = {}
                    picked = fields[:rng.randint(1, 4)]
                    # constraint partners first: Width reads
                    # Height, Depth reads GroundPlaneLength
                    picked.sort(key=lambda f: f not in (
                        "Height", "GroundPlaneLength"))
                    for fname in picked:
                        chosen[fname] = random_value(
                            rng, name, fname, chosen)
                    # constraint-coupled fields: if Width or
                    # Depth was chosen without its partner,
                    # the generator already used defaults.
                    args = ",".join(
                        f"'{f}',{lit(v)}"
                        for f, v in chosen.items())
                    src_parts.append(
                        f"a{j}={name}({args});")
                    want = dict(DEFAULTS[name])
                    want.update(chosen)
                    expected.append((f"a{j}", name, want))
                e = env(" ".join(src_parts) + " s=1;")
                for var, name, want in expected:
                    for fname, wv in want.items():
                        got = np.asarray(
                            field(e, var, fname), dtype=float)
                        warr = np.atleast_2d(
                            np.asarray(wv, dtype=float))
                        elements += warr.size
                        if got.shape != warr.shape or not \
                                np.allclose(got, warr,
                                            rtol=1e-12,
                                            atol=1e-15):
                            mismatches += 1
                            if mismatches <= 3:
                                print("mismatch", seed, case,
                                      name, fname, got, warr)
                    for fname, wv in TEXT_DEFAULTS.get(
                            name, {}).items():
                        elements += 1
                        got_t = field(e, var, fname)
                        # step 721 D6: Conductor/Substrate
                        # are metal/dielectric objects whose
                        # Name carries the documented default
                        if fname in ("Conductor", "Substrate"):
                            got_t = got_t.data[0][0]["Name"]
                        if got_t != wv:
                            mismatches += 1
                cases += 1
        print(f"fuzz718 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D8 pin (expectedFailure); D1-D7 closed in
    # step 721 (ext_compat721.py, test_compat721.py) ----

    @unittest.expectedFailure
    def test_d8_em_analysis_and_design(self):
        # MATLAB solves these with MoM; no analytic model
        # here and no fabricated numbers
        e = env("s=impedance(bicone(),1e9);")
        z = np.asarray(e["s"], dtype=complex).ravel()[0]
        self.assertGreater(z.real, 0)
        e = env("a=design(bicone(),2.3e9); s=a.ConeHeight;")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)


if __name__ == "__main__":
    unittest.main()
