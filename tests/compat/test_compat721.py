#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 721 Antenna compatibility (Lane 1).

Addresses D1-D8 of fuzz718-fa.md in ext_compat721.py
plus the bare-name list in mr.py: 1 documented new name
(arrayFactor; absence verified against mr.BUILTINS at
total 5689 before building) and 33 overrides (the 24
step-718 constructors, class, isa, isobject, properties,
show, mesh, design, pattern, impedance).  Contracts from
official MathWorks Antenna Toolbox pages: bare
constructor forms; class/isa/isobject/properties on all
24 classes; wireStack(libant) conversion for the
documented eligible elements present in Taraz (dipole,
dipoleFolded, dipoleMeander, dipoleCycloid); property
assignment revalidates documented constraints via
_HANDLE_STRUCT_ASSIGN_HOOK chaining PREV; wireStack Name
and FeedLocation read-only; Conductor/Substrate real
metal/dielectric objects (step-517 catalog); conformal
default bowtie with documented Length 0.2; design of
rectangular/circular/conformal arrays at documented
half-wavelength spacing; show/mesh on all 24 classes;
arrayFactor documented defaults az -180:5:180 and
el -90:5:90 returning an el-by-az dB matrix.  Labelled
guesses: wireStack names for folded/meander/cycloid,
circular design radius from half-wavelength chord,
arrayFactor normalisation by sum of |weights| and
column-major taper order.  Seeded fuzz (three seeds)
against documented defaults, assignment constraints and
a closed-form phasor sum.  Remainders pinned
expectedFailure: MoM pattern/impedance and element
design, methods, nested assignment, triangular-lattice
arrayFactor, absent catalog names (pifa and kin).
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES24 = ("rectangularArray circularArray conformalArray "
           "infiniteArray patchMicrostripCircular "
           "patchMicrostripElliptical "
           "patchMicrostripTriangular "
           "patchMicrostripInsetfed patchMicrostripEnotch "
           "patchMicrostripHnotch dipoleCycloid "
           "dipoleHelixMultifilar helixMultifilar wireStack "
           "monopoleRadial invertedL invertedLcoplanar "
           "invertedFcoplanar reflector reflectorCorner "
           "reflectorCylindrical quadCustom bicone "
           "monocone").split()
NEW = ["arrayFactor"]
OVERRIDES = NAMES24 + ("class isa isobject properties "
                       "show mesh design pattern "
                       "impedance").split()
REJECTED = ("pifa discone dipoleBlade biquad loopCircular "
            "loopRectangular cloverleaf dipoleCrossed "
            "dipoleJ dipoleVee bowtieRounded lpda rhombic "
            "cassegrain cavity coneangle2size").split()
C_LIGHT = 299792458.0


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat721(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 1)
        self.assertEqual(len(OVERRIDES), 33)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 16)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES24 + NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_bare_forms_all24(self):
        for n in NAMES24:
            e = env(f"a={n}; s=class(a);")
            self.assertEqual(e["s"], n)

    def test_d2_class_isa_isobject_properties(self):
        for n in NAMES24:
            e = env(f"s=[isa({n}(),'{n}') "
                    f"isobject({n}())];")
            self.assertTrue(bool(get(e).ravel()[0]), n)
            self.assertTrue(bool(get(e).ravel()[1]), n)
            e = env(f"p=properties({n}()); s=numel(p);")
            self.assertGreater(get(e).ravel()[0], 3, n)
        e = env("p=properties('bicone'); s=p{1};")
        self.assertEqual(e["s"], "ConeHeight")
        # prior classes still identified (517 chaining)
        self.assertEqual(env("s=class(dipole());")["s"],
                         "dipole")
        self.assertEqual(env("s=class(1);")["s"], "double")

    def test_d3_wirestack_conversion(self):
        e = env("a=wireStack(dipole()); "
                "s=[a.FeedVoltage a.FeedPhase "
                "a.FeedLocation];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 0, 0, 0, 0])
        self.assertEqual(
            env("a=wireStack(dipole()); s=a.Name;")["s"],
            "Dipole")
        for src in ("dipoleFolded()", "dipoleMeander()",
                    "dipoleCycloid()"):
            e = env(f"a=wireStack({src}); s=class(a);")
            self.assertEqual(e["s"], "wireStack")
        # ineligible documented-absent / non-wire elements
        for src in ("bicone()", "monopole()", "helix()"):
            with self.assertRaises(Exception, msg=src):
                env(f"a=wireStack({src}); s=1;")

    def test_d4_assignment_revalidates(self):
        with self.assertRaises(Exception):
            env("a=monopoleRadial(); a.Width=10; s=1;")
        with self.assertRaises(Exception):
            env("a=invertedL(); a.Width=0.01; s=1;")
        with self.assertRaises(Exception):
            env("a=reflectorCylindrical(); a.Depth=0.15;"
                " s=1;")
        with self.assertRaises(Exception):
            env("a=helixMultifilar(); a.NumArms=3; s=1;")
        with self.assertRaises(Exception):
            env("a=bicone(); a.ConeHeight=-1; s=1;")
        with self.assertRaises(Exception):
            env("a=bicone(); a.Bogus=1; s=1;")
        e = env("a=monopoleRadial(); a.Width=0.05;"
                " a.NumRadials=8; s=[a.Width a.NumRadials];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.05, 8])
        e = env("a=reflector(); a.GroundPlaneLength=inf;"
                " s=a.Spacing;")
        np.testing.assert_allclose(get(e).ravel(), [0.075])

    def test_d5_wirestack_readonly(self):
        with self.assertRaises(Exception):
            env("a=wireStack(); a.Name='X'; s=1;")
        with self.assertRaises(Exception):
            env("a=wireStack(); a.FeedLocation=[1 0 0];"
                " s=1;")
        e = env("a=wireStack(); a.FeedVoltage=2;"
                " s=a.FeedVoltage;")
        np.testing.assert_allclose(get(e).ravel(), [2])

    def test_d6_conductor_substrate_objects(self):
        self.assertEqual(
            env("a=bicone(); s=class(a.Conductor);")["s"],
            "metal")
        self.assertEqual(
            env("a=patchMicrostripCircular();"
                " s=class(a.Substrate);")["s"], "dielectric")
        e = env("a=bicone('Conductor','Steel');"
                " s=a.Conductor.Conductivity;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [6990000.0])
        e = env("a=helixMultifilar(); a.Substrate='FR4';"
                " s=a.Substrate.EpsilonR;")
        np.testing.assert_allclose(get(e).ravel(), [4.8])
        # nested default element materialised too
        self.assertEqual(
            env("a=rectangularArray();"
                " s=class(a.Element.Conductor);")["s"],
            "metal")

    def test_d7_conformal_bowtie_length(self):
        e = env("a=conformalArray();"
                " s=[a.Element{2}.Length "
                "a.Element{2}.FlareAngle];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.2, 90])
        self.assertEqual(
            env("a=conformalArray();"
                " s=class(a.Element{2});")["s"],
            "bowtieTriangular")

    def test_d8_show_mesh_design_arrayfactor(self):
        for n in NAMES24:
            e = env(f"show({n}()); mesh({n}()); s=1;")
            np.testing.assert_allclose(get(e).ravel(), [1])
        with self.assertRaises(Exception):
            env("m=mesh(bicone()); s=1;")
        lam = C_LIGHT / 100e6
        e = env("a=design(rectangularArray(),100e6);"
                " s=[a.RowSpacing a.ColumnSpacing "
                "a.Element.Length];")
        np.testing.assert_allclose(
            get(e).ravel(), [lam / 2, lam / 2, 1.5],
            rtol=1e-12)
        e = env("a=design(circularArray(),100e6);"
                " s=a.Radius;")
        np.testing.assert_allclose(
            get(e).ravel(),
            [(lam / 2) / (2 * math.sin(math.pi / 6))],
            rtol=1e-12)
        e = env("a=design(conformalArray(),100e6);"
                " s=[a.Element{1}.Length "
                "a.ElementPosition(2,3)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1.5, 0.15], rtol=1e-9)
        # arrayFactor documented defaults and broadside
        e = env("[af,az,el]=arrayFactor("
                "rectangularArray(),70e6);"
                " s=[size(af,1) size(af,2) az(1) az(end) "
                "el(1) el(end) max(max(af))];")
        np.testing.assert_allclose(
            get(e).ravel(), [37, 73, -180, 180, -90, 90, 0],
            atol=1e-9)
        # two elements lambda/2 apart: null along x axis
        e = env("a=rectangularArray('Size',[1 2],"
                "'ColumnSpacing',1);"
                " af=arrayFactor(a,149896229,0,0); s=af;")
        self.assertLess(get(e).ravel()[0], -100)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        # (constructor, field, valid generator, invalid)
        assign_specs = [
            ("monopoleRadial", "Width",
             lambda r: r.uniform(0.01, 0.2), 10.0),
            ("bicone", "ConeHeight",
             lambda r: r.uniform(0.005, 0.06), -1.0),
            ("circularArray", "Radius",
             lambda r: r.uniform(0.1, 3.0), -0.5),
            ("quadCustom", "BoomLength",
             lambda r: r.uniform(0.05, 0.5), 0.0),
            ("reflectorCorner", "CornerAngle",
             lambda r: r.uniform(30, 150), None),
            ("dipoleCycloid", "LoopRadius",
             lambda r: r.uniform(0.05, 0.6), -0.1),
        ]
        for seed in (721, 1721, 2721):
            rng = random.Random(seed)
            for case in range(80):
                name, fname, gen, bad = assign_specs[
                    case % len(assign_specs)]
                val = gen(rng)
                # random rectangular array factor vs
                # closed-form phasor sum (independent loop)
                rows, cols = rng.randint(1, 4), \
                    rng.randint(1, 4)
                rs, cs = rng.uniform(0.2, 2), \
                    rng.uniform(0.2, 2)
                freq = rng.uniform(50e6, 300e6)
                az = rng.uniform(-180, 180)
                el = rng.uniform(-90, 90)
                taper = rng.uniform(0.5, 2)
                src = (
                    f"a={name}(); a.{fname}={val!r}; "
                    f"ra=rectangularArray('Size',"
                    f"[{rows} {cols}],'RowSpacing',{rs!r},"
                    f"'ColumnSpacing',{cs!r},"
                    f"'AmplitudeTaper',{taper!r}); "
                    f"af=arrayFactor(ra,{freq!r},{az!r},"
                    f"{el!r}); "
                    f"da=design(ra,{freq!r}); "
                    f"s=[a.{fname} af da.RowSpacing "
                    f"class(a)=='{name}'];")
                # class comparison yields logical in s mix;
                # keep numeric part only via separate check
                src = src.replace(
                    f" class(a)=='{name}'", "")
                e = env(src)
                got = get(e).ravel()
                k = 2 * math.pi * freq / C_LIGHT
                u = (math.cos(math.radians(el)) *
                     math.cos(math.radians(az)),
                     math.cos(math.radians(el)) *
                     math.sin(math.radians(az)),
                     math.sin(math.radians(el)))
                total = 0j
                for c in range(cols):
                    for r in range(rows):
                        x = (c - (cols - 1) / 2) * cs
                        y = (r - (rows - 1) / 2) * rs
                        total += taper * np.exp(
                            1j * k * (x * u[0] + y * u[1]))
                want_af = 20 * math.log10(
                    max(abs(total) / (taper * rows * cols),
                        1e-300))
                want = np.array(
                    [val, want_af, C_LIGHT / freq / 2])
                elements += len(want) + 1
                if not np.allclose(got, want, rtol=1e-9,
                                   atol=1e-9):
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, case, got,
                              want)
                if bad is not None:
                    elements += 1
                    try:
                        env(f"a={name}(); a.{fname}={bad!r};"
                            " s=1;")
                        mismatches += 1
                        print("invalid accepted", name, fname)
                    except Exception:
                        pass
                cases += 1
        print(f"compat721 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 200)

    # ---- remainders (documented ideal, currently failing) ----
    @unittest.expectedFailure
    def test_r_impedance_bicone_mom(self):
        e = env("s=impedance(bicone(),1e9);")
        z = np.asarray(e["s"], dtype=complex).ravel()[0]
        self.assertGreater(z.real, 0)

    @unittest.expectedFailure
    def test_r_design_bicone_catalog(self):
        e = env("a=design(bicone(),2.3e9); s=a.ConeHeight;")
        self.assertGreater(get(e).ravel()[0], 0)

    @unittest.expectedFailure
    def test_r_pattern_rectangular_mom(self):
        e = env("s=pattern(rectangularArray(),70e6,0,90);")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    @unittest.expectedFailure
    def test_r_methods(self):
        e = env("s=methods(bicone());")
        self.assertGreater(len(e["s"].data), 0)

    @unittest.expectedFailure
    def test_r_nested_assignment_revalidates(self):
        with self.assertRaises(Exception):
            env("a=rectangularArray();"
                " a.Element.Length=-1; s=1;")

    @unittest.expectedFailure
    def test_r_arrayfactor_triangular(self):
        e = env("a=rectangularArray('Lattice',"
                "'Triangular');"
                " af=arrayFactor(a,70e6,0,90); s=af;")
        self.assertTrue(np.isfinite(get(e).ravel()[0]))

    @unittest.expectedFailure
    def test_r_pifa_present(self):
        self.assertIn("pifa", mr.BUILTINS)

    @unittest.expectedFailure
    def test_r_wirestack_loopcircular(self):
        e = env("a=wireStack(loopCircular()); s=a.Name;")
        self.assertEqual(e["s"], "Circular loop")


if __name__ == "__main__":
    unittest.main()
