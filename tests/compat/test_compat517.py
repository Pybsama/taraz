#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 517: closing Antenna defects D1-D8 of 514.

D1 class/isa/isobject for all 18 antenna classes; D2 pattern /
impedance / design / show / mesh with a labelled analytic
thin-wire model (induced EMF, Balanis) for dipole / monopole /
monopoleCylindrical and explicit errors elsewhere (no MoM, no
fabricated numbers); D3 the nine remaining catalog
constructors; D4 metal / dielectric with only the catalog
values the official pages document; D5 bare constructors via
mr.py.  D6 (self-contradicting documented defaults) and D7
(assignment revalidation, impossible on the struct
representation) remain pinned; D8 only documented constraints
were added.  Seeded fuzz (seed 517517) vs documented
defaults/constraints and the analytic anchors (half-wave
dipole 73.13+42.5j ohm, directivity 1.641 = 2.15 dBi).
Builtins 4,001 at lane start, +16 new names (class/isa/
isobject are overrides).
"""
import unittest

import numpy as np
from scipy.special import sici

import mr

NEW = ("bowtieTriangular vivaldi yagiUda linearArray horn "
       "slot dipoleFolded invertedF monopoleTopHat metal "
       "dielectric pattern impedance design show mesh").split()
CLASSES = ("dipole monopole monopoleCylindrical "
           "dipoleMeander helix spiralArchimedean "
           "patchMicrostrip lumpedElement bowtieTriangular "
           "vivaldi yagiUda linearArray horn slot "
           "dipoleFolded invertedF monopoleTopHat metal "
           "dielectric").split()
REJECTED = ("dipoleAntenna monopoleAntenna helixAntenna "
            "patchAntenna spiralAntenna cylinderToStrip "
            "stripToCylinder helixPitch2Spacing lumpedLoad "
            "antennaDipole yagi hornAntenna slotAntenna "
            "bowtie foldedDipole LinearArray DIPOLE").split()


def env(src):
    return mr.run_source(src).env


def lit(v):
    if isinstance(v, str):
        return f"'{v}'"
    if isinstance(v, (list, tuple, np.ndarray)):
        return "[" + " ".join(repr(float(x)) for x in v) + "]"
    return repr(float(v))


def dipole_z(length, radius, freq):
    """Independent induced-EMF reference (Balanis)."""
    c, eta, euler = 299792458.0, 376.730313668, \
        0.5772156649015329
    k = 2 * np.pi * freq / c
    kl = k * length
    si = lambda x: sici(x)[0]
    ci = lambda x: sici(x)[1]
    rm = eta / (2 * np.pi) * (
        euler + np.log(kl) - ci(kl)
        + 0.5 * np.sin(kl) * (si(2 * kl) - 2 * si(kl))
        + 0.5 * np.cos(kl) * (euler + np.log(kl / 2)
                              + ci(2 * kl) - 2 * ci(kl)))
    xm = eta / (4 * np.pi) * (
        2 * si(kl) + np.cos(kl) * (2 * si(kl) - si(2 * kl))
        - np.sin(kl) * (2 * ci(kl) - ci(2 * kl)
                        - ci(2 * k * radius ** 2 / length)))
    return (rm + 1j * xm) / np.sin(kl / 2) ** 2


class TestCompat517(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_d1_class_isa_isobject(self):
        src = "".join(f"x{i}={n}();c{i}=class(x{i});"
                      f"i{i}=isa(x{i},'{n}');"
                      f"o{i}=isobject(x{i});"
                      for i, n in enumerate(CLASSES))
        src += "s=struct('Length',1);cs=class(s);"
        e = env(src)
        for i, n in enumerate(CLASSES):
            self.assertEqual(e[f"c{i}"], n)
            self.assertTrue(bool(e[f"i{i}"][0, 0]))
            self.assertTrue(bool(e[f"o{i}"][0, 0]))
        self.assertEqual(e["cs"], "struct")

    def test_d5_bare_constructors(self):
        src = "".join(f"x{i}={n};c{i}=class(x{i});"
                      for i, n in enumerate(CLASSES))
        e = env(src)
        for i, n in enumerate(CLASSES):
            self.assertEqual(e[f"c{i}"], n)
        e = env("a=dipole; L=a.Length;")
        self.assertEqual(e["L"][0, 0], 2)

    def test_documented_defaults(self):
        e = env("b=bowtieTriangular();v=vivaldi();"
                "y=yagiUda();la=linearArray();h=horn();"
                "s=slot();df=dipoleFolded();f=invertedF();"
                "mt=monopoleTopHat();")
        g = lambda k, f: e[k].data[0][0][f]
        self.assertEqual((g("b", "Length")[0, 0],
                          g("b", "FlareAngle")[0, 0]), (0.2, 90))
        self.assertEqual(
            (g("v", "TaperLength")[0, 0],
             g("v", "ApertureWidth")[0, 0],
             g("v", "OpeningRate")[0, 0],
             g("v", "SlotLineWidth")[0, 0],
             g("v", "CavityDiameter")[0, 0],
             g("v", "CavityToTaperSpacing")[0, 0],
             g("v", "GroundPlaneLength")[0, 0],
             g("v", "GroundPlaneWidth")[0, 0],
             g("v", "FeedOffset")[0, 0]),
            (0.243, 0.105, 25, 5e-04, 0.024, 0.023, 0.3,
             0.125, -0.1045))
        self.assertEqual(
            (g("y", "NumDirectors")[0, 0],
             g("y", "DirectorLength")[0, 0],
             g("y", "DirectorSpacing")[0, 0],
             g("y", "ReflectorLength")[0, 0],
             g("y", "ReflectorSpacing")[0, 0]),
            (3, 0.408, 0.34, 0.5, 0.25))
        self.assertEqual(env("c=class(yagiUda().Exciter);")
                         ["c"], "dipoleFolded")
        self.assertEqual(
            (g("la", "NumElements")[0, 0],
             g("la", "ElementSpacing")[0, 0],
             g("la", "AmplitudeTaper")[0, 0],
             g("la", "PhaseShift")[0, 0]), (2, 2, 1, 0))
        self.assertEqual(
            (g("h", "FlareLength")[0, 0],
             g("h", "FlareWidth")[0, 0],
             g("h", "FlareHeight")[0, 0],
             g("h", "Length")[0, 0], g("h", "Width")[0, 0],
             g("h", "Height")[0, 0],
             g("h", "FeedWidth")[0, 0],
             g("h", "FeedHeight")[0, 0]),
            (0.102, 0.0571, 0.0338, 0.05, 0.019, 0.0095,
             1e-04, 0.0048))
        np.testing.assert_allclose(
            g("h", "FeedOffset").ravel(), [-0.0155, 0])
        self.assertEqual(
            (g("s", "Length")[0, 0], g("s", "Width")[0, 0],
             g("s", "GroundPlaneLength")[0, 0],
             g("s", "GroundPlaneWidth")[0, 0],
             g("s", "FeedOffset")[0, 0]),
            (1, 0.1, 1.5, 1.5, 0))
        np.testing.assert_allclose(
            g("s", "SlotCenter").ravel(), [0, 0, 0])
        self.assertEqual(
            (g("df", "Length")[0, 0], g("df", "Width")[0, 0],
             g("df", "Spacing")[0, 0]), (2, 0.018, 0.0245))
        self.assertEqual(
            (g("f", "Height")[0, 0], g("f", "Width")[0, 0],
             g("f", "LengthToOpenEnd")[0, 0],
             g("f", "LengthToShortEnd")[0, 0],
             g("f", "GroundPlaneLength")[0, 0],
             g("f", "GroundPlaneWidth")[0, 0]),
            (0.014, 0.002, 0.031, 0.006, 0.1, 0.1))
        self.assertEqual(
            (g("mt", "Height")[0, 0],
             g("mt", "GroundPlaneLength")[0, 0],
             g("mt", "TopHatLength")[0, 0],
             g("mt", "TopHatWidth")[0, 0],
             g("mt", "Substrate")),
            (1, 2, 0.25, 0.25, "Air"))

    def test_metal_dielectric_catalog(self):
        e = env("p=metal();st=metal('Steel');"
                "br=metal('Brass');"
                "cu=metal('Name','Annealed Copper',"
                "'Conductivity',5.8001e07,'Thickness',1e-04);"
                "a=dielectric();t=dielectric('Teflon');"
                "f=dielectric('FR4');"
                "sub=dielectric('Name',{'Air','Teflon'},"
                "'EpsilonR',[1 2.1],'Thickness',[.002 .004],"
                "'LossTangent',[0 2e-04]);")
        g = lambda k, f: e[k].data[0][0][f]
        self.assertEqual(g("p", "Name"), "PEC")
        self.assertTrue(np.isinf(g("p", "Conductivity")[0, 0]))
        self.assertEqual(g("p", "Thickness")[0, 0], 0)
        self.assertEqual((g("st", "Conductivity")[0, 0],
                          g("st", "Thickness")[0, 0]),
                         (6990000, 6.8e-04))
        self.assertEqual(g("br", "Conductivity")[0, 0],
                         15900000)
        self.assertEqual(g("cu", "Conductivity")[0, 0],
                         58001000)
        self.assertEqual((g("a", "Name"),
                          g("a", "EpsilonR")[0, 0],
                          g("a", "LossTangent")[0, 0],
                          g("a", "Thickness")[0, 0]),
                         ("Air", 1, 0, 0.006))
        self.assertEqual((g("t", "EpsilonR")[0, 0],
                          g("t", "LossTangent")[0, 0]),
                         (2.1, 2e-04))
        self.assertEqual((g("f", "EpsilonR")[0, 0],
                          g("f", "LossTangent")[0, 0]),
                         (4.8, 0.026))
        np.testing.assert_allclose(
            g("sub", "EpsilonR").ravel(), [1, 2.1])
        # undocumented catalog values: explicit error
        for src in ("m=metal('Copper');",
                    "m=metal('Silver');",
                    "d=dielectric('Foam');",
                    "m=metal('Conductivity',1e4);",
                    "m=metal('Thickness',2e-3);",
                    "m=metal('Conductivity',Inf,"
                    "'Thickness',1e-4);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_analytic_anchors(self):
        # half-wave thin dipole: 73.13+42.5j, 2.15 dBi
        lam = 299792458.0 / 75e6
        e = env(f"a=dipole('Length',{lam / 2!r},"
                f"'Width',{4 * 0.001 * lam!r});"
                "z=impedance(a,75e6);"
                "d=pattern(a,75e6,0,0);"
                "dn=pattern(a,75e6,0,90);")
        self.assertAlmostEqual(e["z"][0, 0].real, 73.13,
                               delta=0.1)
        self.assertAlmostEqual(e["z"][0, 0].imag, 42.5,
                               delta=0.1)
        self.assertAlmostEqual(e["d"][0, 0], 2.15, delta=0.01)
        self.assertLess(e["dn"][0, 0], -60)
        # monopole = half the image dipole
        e = env("z=impedance(monopole(),75e6);"
                "d=pattern(monopole(),75e6,0,0);"
                "db=pattern(monopole(),75e6,0,-45);")
        want = 0.5 * dipole_z(2.0, 0.01 / 4, 75e6)
        self.assertAlmostEqual(e["z"][0, 0], want, places=9)
        self.assertAlmostEqual(e["d"][0, 0], 5.16, delta=0.02)
        self.assertLess(e["db"][0, 0], -60)
        # no MoM: explicit errors, never fabricated numbers
        for src in ("z=impedance(horn(),15e9);",
                    "d=pattern(patchMicrostrip(),1.67e9,0,90);",
                    "z=impedance(dipole('FeedOffset',0.1),"
                    "75e6);",
                    "m=mesh(dipole());",
                    "z=impedance(dipole('Conductor',"
                    "metal('Steel')),75e6);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_design_and_show(self):
        e = env("a=design(dipole(),100e6);"
                "la=design(linearArray,100e6);"
                "la2=design(linearArray,100e6,monopole());")
        lam = 299792458.0 / 100e6
        # uniform scaling from catalog 75 MHz: 2*75/100 = 1.5,
        # within 0.07% of exact lambda/2 (catalog uses 3e8)
        self.assertAlmostEqual(
            e["a"].data[0][0]["Length"][0, 0], 1.5, places=9)
        self.assertLess(
            abs(e["a"].data[0][0]["Length"][0, 0] - lam / 2)
            / (lam / 2), 0.001)
        self.assertAlmostEqual(
            e["la"].data[0][0]["ElementSpacing"][0, 0],
            lam / 2, places=9)
        self.assertEqual(
            env("c=class(design(linearArray,100e6,"
                "monopole()).Element);")["c"], "monopole")
        env("show(yagiUda());pattern(dipole(),75e6);"
            "mesh(dipole());")

    def test_invalid_inputs_error(self):
        for src in (
                "a=bowtieTriangular('FlareAngle',175);",
                "a=bowtieTriangular('FlareAngle',5);",
                "a=dipoleFolded('Width',0.2);",
                "a=dipoleFolded('Spacing',0.05);",
                "a=invertedF('Width',0.01);",
                "a=monopoleTopHat('Width',0.5);",
                "a=yagiUda('NumDirectors',21);",
                "a=linearArray('NumElements',0);",
                "a=linearArray('AmplitudeTaper',-1);",
                "a=slot('SlotCenter',[0 0]);",
                "a=horn('Foo',1);",
                "a=invertedF('GroundPlaneLength',Inf);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        rng = np.random.default_rng(517517)
        cases = elements = mismatches = 0

        # constructors: 60 seeded override cases each
        def gen(name):
            u = rng.uniform
            if name == "bowtieTriangular":
                return {"Length": u(0.05, 0.5),
                        "FlareAngle": u(10, 170)}
            if name == "vivaldi":
                return {"TaperLength": u(0.05, 0.5),
                        "ApertureWidth": u(0.02, 0.3),
                        "OpeningRate": u(0, 40),
                        "FeedOffset": u(-0.2, 0)}
            if name == "yagiUda":
                return {"NumDirectors":
                        float(rng.integers(0, 21)),
                        "DirectorLength": u(0.2, 0.6),
                        "DirectorSpacing": u(0.1, 0.5),
                        "ReflectorLength": u(0.3, 0.7),
                        "ReflectorSpacing": u(0.1, 0.4)}
            if name == "linearArray":
                return {"NumElements":
                        float(rng.integers(1, 17)),
                        "ElementSpacing": u(0.05, 3),
                        "AmplitudeTaper": u(0, 2),
                        "PhaseShift": u(-180, 180)}
            if name == "horn":
                return {"FlareLength": u(0.03, 0.3),
                        "FlareWidth": u(0.02, 0.2),
                        "Length": u(0.01, 0.1),
                        "FeedOffset": u(-0.03, 0.03, 2)}
            if name == "slot":
                return {"Length": u(0.2, 2), "Width": u(0.01,
                        0.3), "FeedOffset": u(-0.2, 0.2)}
            if name == "dipoleFolded":
                length = u(0.5, 3)
                return {"Length": length,
                        "Width": length * u(0.002, 0.04),
                        "Spacing": length * u(0.002, 0.015)}
            if name == "invertedF":
                h = u(0.005, 0.05)
                return {"Height": h,
                        "Width": h * u(0.002, 0.2),
                        "LengthToOpenEnd": u(0.01, 0.06),
                        "FeedOffset": u(-0.02, 0.02, 2)}
            if name == "monopoleTopHat":
                h = u(0.3, 2)
                return {"Height": h,
                        "Width": h * u(0.002, 0.2),
                        "TopHatLength": u(0.05, 0.5),
                        "TopHatWidth": u(0.05, 0.5)}
            raise AssertionError(name)

        names = ("bowtieTriangular vivaldi yagiUda "
                 "linearArray horn slot dipoleFolded "
                 "invertedF monopoleTopHat").split()
        for name in names:
            draws = [gen(name) for _ in range(60)]
            src = "".join(
                f"a{i}={name}(" + ",".join(
                    f"'{k}',{lit(v)}" for k, v in d.items())
                + ");" for i, d in enumerate(draws))
            e = env(src)
            for i, d in enumerate(draws):
                cases += 1
                got = e[f"a{i}"].data[0][0]
                for field, want in d.items():
                    want_a = np.atleast_1d(
                        np.asarray(want, dtype=float))
                    got_a = np.asarray(
                        got[field], dtype=float).ravel()
                    elements += want_a.size
                    mismatches += int(np.sum(
                        ~np.isclose(got_a, want_a,
                                    rtol=1e-12, atol=1e-15)))

        # analytic impedance vs independent reference, 400 draws
        n = 400
        lengths = rng.uniform(0.2, 3.5, n)
        widths = rng.uniform(0.001, 0.05, n)
        freqs = rng.uniform(20e6, 300e6, n)
        src = "".join(
            f"z{i}=impedance(dipole('Length',{lengths[i]!r},"
            f"'Width',{widths[i]!r}),{freqs[i]!r});"
            for i in range(n))
        e = env(src)
        for i in range(n):
            cases += 1
            elements += 2
            want = dipole_z(lengths[i], widths[i] / 4,
                            freqs[i])
            got = e[f"z{i}"][0, 0]
            mismatches += int(
                not np.isclose(got, want, rtol=1e-9,
                               atol=1e-9))

        # invalid inputs, 40 cases
        invalid = []
        for i in range(10):
            invalid.append(
                f"a=yagiUda('NumDirectors',{21 + i});")
            invalid.append(
                f"a=bowtieTriangular('FlareAngle',"
                f"{175 + i});")
            invalid.append(
                f"a=dipoleFolded('Length',2,'Spacing',"
                f"{0.04 + 0.01 * i});")
            invalid.append(f"m=metal('Copper{i}');")
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches += 1
            except Exception:
                pass

        print(f"fuzz517 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 9 * 60 + 400 + 40)
        self.assertEqual(mismatches, 0)

    def test_help_examples_run(self):
        for nm in NEW:
            help_text = mr.BUILTIN_HELP[nm]
            examples = [ln.split("مثال:", 1)[1].strip()
                        for ln in help_text.splitlines()
                        if "مثال:" in ln]
            self.assertTrue(examples, nm)
            for ex in examples:
                env(ex + ";")

    @unittest.expectedFailure
    def test_d6_documented_default_contradictions(self):
        # monopole Width: header 0.1 vs executed example 0.01;
        # spiralArchimedean NumArms: header 2 vs example 1.
        # Both cannot hold; the lane kept one side of each.
        e = env("m=monopole();s=spiralArchimedean();")
        self.assertEqual(
            e["m"].data[0][0]["Width"][0, 0], 0.1)
        self.assertEqual(
            e["s"].data[0][0]["NumArms"][0, 0], 1)

    @unittest.expectedFailure
    def test_d7_assignment_revalidation(self):
        with self.assertRaises(Exception):
            env("a=monopole(); a.Width=0.5;")


if __name__ == "__main__":
    unittest.main()
