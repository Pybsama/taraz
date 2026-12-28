#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 745 RF PCB compatibility (Lane 1).

Addresses D1-D8 of fuzz742-fa.md in ext_compat745.py:
4 documented new names (current, charge, layout,
feedCurrent; absence verified against mr.BUILTINS
before building) and 50 overrides (the 30 step-742
names on a side registry, plus design, sparameters,
area, show, mesh, add, subtract, intersect, copyobj,
class, isa, isobject, properties, methods, get, set,
isvalid, eq, ne and delete delegating for non-RF-PCB
inputs).  Contracts from official MathWorks RF PCB
pages: constructor-named classes, design around
frequency with Z0/LineLength, sparameters of a
component, real Gerber files, dielectric Substrate and
metal Conductor, shape + - & with add/subtract/
intersect/area, current/charge/layout/show/mesh/
feedCurrent.  7 pins removed from test_fuzz742 (D1,
D3, D4, D5, D6, D7, D8), 1 remains (D2 documented MoM
default getZ0 47.6145 vs Hammerstad 50.80).  MoM/FEM,
a real mesh, ODB++/Allegro and coupling/inductance/
shapes as functions cannot exist here; remainders are
pinned expectedFailure below, never claimed closed.
"""
import math
import os
import random
import tempfile
import unittest

import numpy as np

import mr
from test_fuzz742 import ref_microstrip

NEW = "current charge layout feedCurrent".split()
OVERRIDES = (
    "pcbComponent microstripLine coplanarWaveguide "
    "coupledMicrostripLine wilkinsonSplitter "
    "wilkinsonSplitterUnequal "
    "wilkinsonSplitterWideband couplerBranchline "
    "couplerDirectional spiralInductor "
    "traceRectangular traceTee traceCross traceSpiral "
    "traceTapered traceStep radial delta curve "
    "pcbcascade getZ0 getZEven getZOdd "
    "propagationDelay rlgc gerberWrite gerberRead "
    "PCBReader PCBWriter pcbElement design sparameters "
    "area show mesh add subtract intersect copyobj "
    "class isa isobject properties methods get set "
    "isvalid eq ne delete").split()
REJECTED = ("PCBComponent MicrostripLine "
            "CoplanarWaveguide CoupledMicrostripLine "
            "WilkinsonSplitter SpiralInductor "
            "TraceRectangular getz0 propagationdelay "
            "GerberWrite pcbReader pcbwriter").split()
UNBUILT = ("shapes coupling isolation directivity "
           "inductance capacitance").split()
C0 = 299792458.0
MU0 = 4e-7 * math.pi


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def rect_boolean_ref(a, b, op):
    """Exact rectilinear boolean area by coordinate
    compression; a/b are (x0, y0, x1, y1)."""
    xs = sorted({a[0], a[2], b[0], b[2]})
    ys = sorted({a[1], a[3], b[1], b[3]})
    total = 0.0
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx = (xs[i] + xs[i + 1]) / 2
            cy = (ys[j] + ys[j + 1]) / 2
            in_a = a[0] <= cx <= a[2] and a[1] <= cy <= a[3]
            in_b = b[0] <= cx <= b[2] and b[1] <= cy <= b[3]
            keep = {"union": in_a or in_b,
                    "sub": in_a and not in_b,
                    "inter": in_a and in_b}[op]
            if keep:
                total += (xs[i + 1] - xs[i]) \
                    * (ys[j + 1] - ys[j])
    return total


class TestCompat745(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.mkdtemp(prefix="rfpcb745-")
        os.chdir(self._tmp)

    def tearDown(self):
        os.chdir(self._cwd)

    def test_names_present(self):
        self.assertEqual(len(NEW), 4)
        self.assertEqual(len(OVERRIDES), 50)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED + UNBUILT:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW + ["design", "sparameters", "area",
                        "show", "mesh", "add", "subtract",
                        "intersect", "gerberWrite",
                        "gerberRead", "getZ0"]:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_classes_methods_protocol(self):
        cases = [
            ("s=class(pcbComponent());", "pcbComponent"),
            ("s=class(microstripLine());",
             "microstripLine"),
            ("s=class(coplanarWaveguide());",
             "coplanarWaveguide"),
            ("s=class(coupledMicrostripLine());",
             "coupledMicrostripLine"),
            ("s=class(wilkinsonSplitter());",
             "wilkinsonSplitter"),
            ("s=class(couplerDirectional());",
             "couplerDirectional"),
            ("s=class(spiralInductor());",
             "spiralInductor"),
            ("s=class(traceRectangular());",
             "traceRectangular"),
            ("s=class(radial());", "radial"),
            ("s=class(PCBReader());", "PCBReader"),
            ("s=class(PCBWriter());", "PCBWriter"),
        ]
        for src, want in cases:
            self.assertEqual(env(src)["s"], want, src)
        e = env("m=microstripLine();"
                " s=[m.getZ0() isa(m,'microstripLine')"
                " isobject(m) isvalid(m) eq(m,m) ne(m,m)"
                " numel(properties(m))"
                " numel(methods(m)) get(m,'Width')];"
                " set(m,'Width',0.0025);"
                " s2=[get(m,'Width') m.getZ0()];"
                " m2=copyobj(m); m2.Width=0.005;"
                " s3=[m.Width m2.Width eq(m,m2)];"
                " delete(m2); s4=[isvalid(m2) isvalid(m)];")
        np.testing.assert_allclose(
            val(e)[[0, 1, 2, 3, 4, 5, 8]],
            [ref_microstrip(0.005, 0.0016, 2.1)[0],
             1, 1, 1, 1, 0, 0.005], rtol=1e-9)
        np.testing.assert_allclose(
            val(e, "s2"),
            [0.0025, ref_microstrip(0.0025, 0.0016, 2.1)[0]],
            rtol=1e-9)
        np.testing.assert_allclose(val(e, "s3"),
                                   [0.0025, 0.005, 0])
        np.testing.assert_allclose(val(e, "s4"), [0, 1])
        # pcbComponent documented fields
        e = env("p=pcbComponent();"
                " s=[p.NumLayers numel(p.Layers)"
                " p.FeedLocations(1,1)"
                " p.FeedLocations(2,1) p.ViaDiameter];"
                " t=class(p.BoardShape);"
                " u=p.FeedViaModel;"
                " s2=layout(p).NumLayers;")
        np.testing.assert_allclose(
            val(e), [3, 3, -0.02, 0.02, 0.001], rtol=1e-12)
        self.assertEqual(e["t"], "traceRectangular")
        self.assertTrue(e["u"])
        np.testing.assert_allclose(val(e, "s2"), [3])
        # read-only derived / method assignment errors
        for src in ("t=traceRectangular(); t.Area=1; s=1;",
                    "m=microstripLine(); m.getZ0=1; s=1;",
                    "m=microstripLine('Bogus',1); s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)
        # delegation: antenna class/design, plain struct
        e = env("s=class(dipole());"
                " s2=design(dipole(),100e6).Length;")
        self.assertEqual(e["s"], "dipole")
        np.testing.assert_allclose(val(e, "s2"), [1.5])

    def test_d2_dispersion_and_loss(self):
        e = env("m=microstripLine('Substrate',"
                "dielectric('FR4'),'Conductor',"
                "metal('Name','Copper','Conductivity',"
                "5.8e7,'Thickness',35e-6));"
                " [r,l,g,c]=rlgc(m,2e9);"
                " s=[getZ0(m) getZ0(m,2e9) r l g c"
                " propagationDelay(m)"
                " propagationDelay(m,2e9)];")
        v = val(e)
        # dispersion lowers Z0, raises delay; loss R,G > 0
        self.assertLess(v[1], v[0])
        self.assertGreater(v[2], 0)
        self.assertGreater(v[4], 0)
        self.assertGreater(v[7], v[6])
        # RLGC identities at the dispersed Z0
        self.assertAlmostEqual(math.sqrt(v[3] / v[5]),
                               v[1], places=6)
        # default object stays static and lossless
        e = env("[r,l,g,c]=rlgc(microstripLine(),2e9);"
                " s=[r g getZ0(microstripLine(),2e9)"
                " getZ0(microstripLine())];")
        v = val(e)
        np.testing.assert_allclose(v[:2], [0, 0])
        self.assertLess(v[2], v[3])

    def test_d3_real_gerber_file(self):
        e = env("t=traceRectangular('Length',0.02,"
                "'Width',0.005,'CenterX',0.01);"
                " gerberWrite(t,'board745.gbr');"
                " s=exist('board745.gbr','file');"
                " r=gerberRead('board745.gbr');"
                " s2=[r.Bounds r.Area]; t2=r.ElementType;")
        np.testing.assert_allclose(val(e), [2])
        np.testing.assert_allclose(
            val(e, "s2"), [0.0, -0.0025, 0.02, 0.0025,
                            1e-4], rtol=1e-9)
        self.assertEqual(e["t2"], "traceRectangular")
        with open("board745.gbr", encoding="utf-8") as fh:
            text = fh.read()
        for marker in ("%FSLAX46Y46*%", "%MOMM*%", "G36*",
                       "G37*", "M02*"):
            self.assertIn(marker, text)
        # foreign Gerber without our comment
        with open("foreign745.gbr", "w",
                  encoding="utf-8") as fh:
            fh.write("%FSLAX46Y46*%\n%MOMM*%\n"
                     "%ADD10C,0.100000*%\nD10*\nG36*\n"
                     "X0Y0D02*\nX10000000Y0D01*\n"
                     "X10000000Y5000000D01*\n"
                     "X0Y5000000D01*\nX0Y0D01*\nG37*\n"
                     "M02*\n")
        e = env("r=gerberRead('foreign745.gbr');"
                " s=[r.Bounds r.Area r.Exists];"
                " t=r.ElementType;")
        np.testing.assert_allclose(
            val(e), [0, 0, 0.01, 0.005, 5e-5, 1],
            rtol=1e-9)
        self.assertEqual(e["t"], "")
        # PCBWriter / PCBReader on the real file
        e = env("w=PCBWriter(pcbComponent());"
                " gerberWrite(w,'writer745.gbr');"
                " r=PCBReader('writer745.gbr');"
                " s=[r.NumLayers r.Exists];"
                " t=r.ElementType;")
        np.testing.assert_allclose(val(e), [3, 1])
        self.assertEqual(e["t"], "pcbComponent")
        with self.assertRaises(Exception):
            env("r=gerberRead('missing745.gbr'); s=1;")

    def test_d4_design(self):
        e = env("m0=microstripLine();"
                " m=design(m0,3e9,'Z0',70,'LineLength',1.5);"
                " s=[m.Width m.Length getZ0(m) m0.Width];")
        v = val(e)
        np.testing.assert_allclose(v[0], 0.0030, rtol=1e-2)
        self.assertAlmostEqual(v[2], 70.0, places=6)
        np.testing.assert_allclose(v[3], 0.005)
        _z, ee = ref_microstrip(v[0], 0.0016, 2.1)
        np.testing.assert_allclose(
            v[1], 1.5 * C0 / (3e9 * math.sqrt(ee)),
            rtol=1e-9)
        # CPW and coupled design hit the target Z0
        e = env("c=design(coplanarWaveguide(),2e9,'Z0',50);"
                " k=design(coupledMicrostripLine(),2e9,"
                "'Z0',50,'Coupling',10);"
                " s=[getZ0(c) getZ0(k) k.Spacing];")
        v = val(e)
        np.testing.assert_allclose(v[:2], [50, 50],
                                   rtol=1e-9)
        self.assertAlmostEqual(
            math.exp(-v[2] / 0.0016), 10 ** (-10 / 20),
            places=9)
        # wilkinson / branchline / directional / spiral
        e = env("w=design(wilkinsonSplitter(),2e9);"
                " b=design(couplerBranchline(),2e9);"
                " d=design(couplerDirectional(),2e9,"
                "'Coupling',10);"
                " i=design(spiralInductor(),2e9,"
                "'Inductance',5e-9);"
                " s=[w.Resistance w.SplitLineLength"
                " b.SeriesLineLength d.Coupling"
                " i.Inductance];")
        v = val(e)
        np.testing.assert_allclose(v[0], 100)
        self.assertGreater(v[1], 0)
        self.assertGreater(v[2], 0)
        self.assertAlmostEqual(v[3], 10.0, delta=0.5)
        np.testing.assert_allclose(v[4], 5e-9, rtol=1e-6)

    def test_d5_sparameters(self):
        # wilkinson at centre: matched, -3 dB, isolated
        e = env("w=design(wilkinsonSplitter(),2e9);"
                " sp=sparameters(w,2e9);"
                " s=[abs(sp.Parameters(1,1))"
                " abs(sp.Parameters(2,1))"
                " abs(sp.Parameters(3,1))"
                " abs(sp.Parameters(2,3)) sp.NumPorts];")
        np.testing.assert_allclose(
            val(e), [0, 1 / math.sqrt(2), 1 / math.sqrt(2),
                     0, 3], atol=1e-9)
        # branchline at centre: through + coupled -3 dB
        e = env("b=design(couplerBranchline(),2e9);"
                " sp=sparameters(b,2e9);"
                " s=[abs(sp.Parameters(1,1))"
                " abs(sp.Parameters(2,1))"
                " abs(sp.Parameters(3,1))"
                " abs(sp.Parameters(4,1))];")
        np.testing.assert_allclose(
            val(e), [0, 1 / math.sqrt(2), 1 / math.sqrt(2),
                     0], atol=1e-9)
        # coupled line designed to Z0=50 at centre:
        # reciprocal, unitary, isolated
        e = env("k=design(coupledMicrostripLine(),2e9,"
                "'Z0',50); sp=sparameters(k,2e9); s=1;")
        s_mat = np.asarray(e["sp"].data[0][0]["Parameters"],
                           dtype=complex)
        np.testing.assert_allclose(
            s_mat.conj().T @ s_mat, np.eye(4), atol=1e-9)
        np.testing.assert_allclose(s_mat, s_mat.T,
                                   atol=1e-9)
        self.assertLess(abs(s_mat[3, 0]), 1e-9)
        self.assertGreater(abs(s_mat[2, 0]), 0.04)
        # cascade of two lines equals one long line
        e = env("a=microstripLine('Length',0.01);"
                " b=microstripLine('Length',0.02);"
                " sp1=sparameters(pcbcascade(a,b),1e9);"
                " sp2=sparameters(microstripLine("
                "'Length',0.03),1e9);"
                " s=[abs(sp1.Parameters(2,1)"
                "-sp2.Parameters(2,1))"
                " abs(sp1.Parameters(1,1)"
                "-sp2.Parameters(1,1))];")
        np.testing.assert_allclose(val(e), [0, 0],
                                   atol=1e-12)
        # frequency vector + delegation to data form
        e = env("sp=sparameters(microstripLine(),"
                "[1e9 2e9]);"
                " s=[sp.NumPorts numel(sp.Frequencies)];"
                " sp2=sparameters([0.1 0.2;0.8 0.1],1e9);"
                " s2=sp2.Parameters(1,2);")
        np.testing.assert_allclose(val(e), [2, 2])
        np.testing.assert_allclose(val(e, "s2"), [0.2])
        # coupling properties are consistent
        e = env("c=couplerDirectional();"
                " s=[c.Coupling c.Isolation"
                " c.Directivity];")
        v = val(e)
        self.assertGreater(v[1], v[0])
        self.assertAlmostEqual(v[2], v[1] - v[0], places=9)

    def test_d6_shape_boolean(self):
        e = env("a=traceRectangular('Length',0.02,"
                "'Width',0.01);"
                " b=traceRectangular('Length',0.02,"
                "'Width',0.01,'CenterX',0.01);"
                " u=a+b; d=a-b; i=a&b;"
                " s=[u.Area d.Area i.Area area(a)"
                " add(a,b).Area subtract(a,b).Area"
                " intersect(a,b).Area];"
                " t=class(u);")
        np.testing.assert_allclose(
            val(e), [3e-4, 1e-4, 1e-4, 2e-4, 3e-4, 1e-4,
                     1e-4], rtol=1e-9)
        self.assertEqual(e["t"], "pcbShape")
        # Center property syncs both ways
        e = env("a=traceRectangular(); a.Center=[0.01 0.02];"
                " s=[a.CenterX a.CenterY a.Center];"
                " a.CenterX=0.03; s2=a.Center;")
        np.testing.assert_allclose(
            val(e), [0.01, 0.02, 0.01, 0.02], rtol=1e-12)
        np.testing.assert_allclose(val(e, "s2"),
                                   [0.03, 0.02], rtol=1e-12)
        # delegation: polyshape subtract / intersect
        e = env("s=area(subtract(polyshape([0 2 2 0],"
                "[0 0 2 2]),polyshape([1 3 3 1],"
                "[1 1 3 3])));")
        np.testing.assert_allclose(val(e), [3.0], rtol=1e-9)

    def test_d7_substrate_conductor(self):
        z_fr4 = ref_microstrip(0.005, 0.0016, 4.8)[0]
        e = env("m=microstripLine(); z1=getZ0(m);"
                " m.Substrate=dielectric('FR4');"
                " s=[z1 getZ0(m) m.EpsilonR];")
        v = val(e)
        self.assertNotAlmostEqual(v[0], v[1], places=3)
        np.testing.assert_allclose(v[1:], [z_fr4, 4.8],
                                   rtol=1e-9)
        # constructor form + nested edit + text material
        e = env("m=microstripLine('Substrate',"
                "dielectric('FR4')); s=getZ0(m);"
                " m2=microstripLine();"
                " m2.Substrate.EpsilonR=4.8; s2=getZ0(m2);"
                " m3=microstripLine(); m3.Conductor='Steel';"
                " [r,l,g,c]=rlgc(m3,1e9); s3=r;")
        np.testing.assert_allclose(val(e), [z_fr4],
                                   rtol=1e-9)
        np.testing.assert_allclose(val(e, "s2"), [z_fr4],
                                   rtol=1e-9)
        self.assertGreater(val(e, "s3")[0], 0)
        # multilayer substrate cell: equal thickness mean
        e = env("m=microstripLine();"
                " m.Substrate={dielectric('FR4'),"
                "dielectric('Teflon')};"
                " s=[m.EpsilonR getZ0(m)];")
        np.testing.assert_allclose(
            val(e), [3.45,
                     ref_microstrip(0.005, 0.0016, 3.45)[0]],
            rtol=1e-9)
        # pcbComponent layers drive EpsilonR / NumLayers
        e = env("p=pcbComponent();"
                " p.Layers={dielectric('FR4'),metal('PEC')};"
                " s=[p.NumLayers p.EpsilonR];")
        np.testing.assert_allclose(val(e), [2, 4.8])

    def test_d8_current_charge_layout_show_mesh(self):
        e = env("m=design(microstripLine(),1e9,'Z0',50,"
                "'LineLength',0.5);"
                " c=current(m,1e9); q=charge(m,1e9);"
                " s=[numel(c.Current) c.Position(end)"
                " abs(c.Current(1)) abs(c.Current(end))"
                " numel(q.Charge) feedCurrent(m,1e9)];")
        v = val(e)
        np.testing.assert_allclose(v[0], 51)
        self.assertGreater(v[1], 0)
        np.testing.assert_allclose(v[2:4], [1, 1],
                                   rtol=1e-9)
        np.testing.assert_allclose(v[4], 51)
        np.testing.assert_allclose(v[5], 0.02, rtol=1e-6)
        e = env("show(microstripLine());"
                " mesh(microstripLine());"
                " s=layout(pcbComponent()).NumLayers;")
        np.testing.assert_allclose(val(e), [3])
        with self.assertRaises(Exception):
            env("s=mesh(microstripLine());")
        # delegation: antenna show/mesh still work
        e = env("show(dipole()); mesh(dipole()); s=1;")
        np.testing.assert_allclose(val(e), [1])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8, atol=1e-14):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=atol):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (745, 1745, 2745):
            rng = random.Random(seed)
            for _case in range(60):
                w = rng.uniform(5e-4, 8e-3)
                h = rng.uniform(4e-4, 3e-3)
                er = rng.uniform(2.0, 10.5)
                er2 = rng.uniform(2.0, 10.5)
                length = rng.uniform(5e-3, 6e-2)
                freq = rng.uniform(5e8, 6e9)
                z0t = rng.uniform(30, 100)
                ll = rng.uniform(0.1, 2.0)
                la, wa = rng.uniform(5e-3, 4e-2), \
                    rng.uniform(2e-3, 2e-2)
                lb, wb = rng.uniform(5e-3, 4e-2), \
                    rng.uniform(2e-3, 2e-2)
                dx = rng.uniform(-0.02, 0.02)
                dy = rng.uniform(-0.01, 0.01)
                tand = rng.uniform(0.0002, 0.03)
                sigma = rng.uniform(1e6, 6e7)
                thick = rng.uniform(1e-5, 7e-5)
                # design reference
                src = (
                    f"d=design(microstripLine('Height',"
                    f"{h!r},'EpsilonR',{er!r}),{freq!r},"
                    f"'Z0',{z0t!r},'LineLength',{ll!r});"
                    f"m=microstripLine('Width',{w!r},"
                    f"'Height',{h!r},'Length',{length!r},"
                    f"'EpsilonR',{er!r});"
                    f"sp=sparameters(m,{freq!r});"
                    f"a=traceRectangular('Length',{la!r},"
                    f"'Width',{wa!r});"
                    f"b=traceRectangular('Length',{lb!r},"
                    f"'Width',{wb!r},'CenterX',{dx!r},"
                    f"'CenterY',{dy!r});"
                    f"m2=microstripLine('Width',{w!r},"
                    f"'Height',{h!r},'EpsilonR',{er!r});"
                    f"m2.Substrate=dielectric('Name','X745',"
                    f"'EpsilonR',{er2!r},'LossTangent',"
                    f"{tand!r},'Thickness',{h!r});"
                    f"m2.Conductor=metal('Name','Y745',"
                    f"'Conductivity',{sigma!r},"
                    f"'Thickness',{thick!r});"
                    "[r,l,g,cc]=rlgc(m2,"
                    f"{freq!r});"
                    f"c=current(m,{freq!r});"
                    f"q=charge(m,{freq!r});"
                    f"gerberWrite(a,'fuzz745.gbr');"
                    "gr=gerberRead('fuzz745.gbr');"
                    "s=[getZ0(d) d.Length d.Width"
                    " real(sp.Parameters(1,1))"
                    " imag(sp.Parameters(1,1))"
                    " real(sp.Parameters(2,1))"
                    " imag(sp.Parameters(2,1))"
                    " (a+b).Area (a-b).Area (a&b).Area"
                    " getZ0(m2) r l g cc"
                    " abs(c.Current(end)) abs(q.Charge(1))"
                    " gr.Bounds];")
                e = env(src)
                got = val(e)
                # design length from solved width: recover
                # width by inverting the reference Z0
                lo, hi = 1e-7, 0.5
                for _ in range(80):
                    mid = (lo + hi) / 2
                    if ref_microstrip(mid, h, er)[0] > z0t:
                        lo = mid
                    else:
                        hi = mid
                w_des = (lo + hi) / 2
                # eps_eff at the actual solved width
                # (the u=1 branch blend may shift it)
                ee_des = ref_microstrip(got[2], h, er)[1]
                len_des = ll * C0 / (freq * math.sqrt(ee_des))
                # TL S reference (ABCD, static)
                z0, ee = ref_microstrip(w, h, er)
                beta = 2 * math.pi * freq * math.sqrt(ee) / C0
                gl = 1j * beta * length
                A = D = np.cosh(gl)
                B = z0 * np.sinh(gl)
                C = np.sinh(gl) / z0
                den = A + B / 50 + C * 50 + D
                s11 = (A + B / 50 - C * 50 - D) / den
                s21 = 2 / den
                ra = (-la / 2, -wa / 2, la / 2, wa / 2)
                rb = (dx - lb / 2, dy - wb / 2,
                      dx + lb / 2, dy + wb / 2)
                # lossy RLGC reference (same behavioural
                # model, independently coded)
                w_eff = w + thick / math.pi * (
                    1 + math.log(max(4 * math.pi * w / thick,
                                     1.0)))
                z0m, ee0 = ref_microstrip(w_eff, h, er2)
                fp = z0m / (2 * MU0 * h)
                ee_f = er2 - (er2 - ee0) / (
                    1 + (freq / fp) ** 2)
                z0f = z0m * math.sqrt(ee0 / ee_f)
                k0 = 2 * math.pi * freq / C0
                alpha_d = (k0 * er2 * (ee_f - 1) * tand
                           / (2 * math.sqrt(ee_f)
                              * (er2 - 1)))
                rs = math.sqrt(math.pi * freq * MU0 / sigma)
                alpha_c = rs / (z0f * w)
                vp = C0 / math.sqrt(ee_f)
                check(got[:2], [z0t, len_des])
                # solved width vs reference bisection
                # (u=1 branch blend allows 0.2% shift)
                check(got[2:3], [w_des], tol=2e-3)
                check(got[3:17], [
                    s11.real, s11.imag,
                    s21.real, s21.imag,
                    rect_boolean_ref(ra, rb, "union"),
                    rect_boolean_ref(ra, rb, "sub"),
                    rect_boolean_ref(ra, rb, "inter"),
                    z0m, 2 * alpha_c * z0f, z0f / vp,
                    2 * alpha_d / z0f, 1.0 / (z0f * vp),
                    1.0, math.sqrt(ee) / C0])
                # Gerber coordinates quantise to 1 nm
                check(got[17:], [-la / 2, -wa / 2,
                                 la / 2, wa / 2],
                      tol=1e-8, atol=1e-9)
                cases += 1
        print(f"fuzz745 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainder pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_mom_default_z0(self):
        # D2: documented MoM getZ0 = 47.6145
        e = env("s=getZ0(microstripLine());")
        np.testing.assert_allclose(val(e), [47.6145],
                                   rtol=1e-3)

    @unittest.expectedFailure
    def test_pin_mesh_mom(self):
        # D8: documented mesh returns MoM mesh data
        e = env("s=mesh(microstripLine());")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_odb_plus_plus(self):
        # D3: ODB++ is a zip archive, not Gerber text
        env("gerberWrite(pcbComponent(),'b745.odb'); s=1;")
        with open("b745.odb", "rb") as fh:
            self.assertEqual(fh.read(2), b"PK")

    @unittest.expectedFailure
    def test_pin_coupling_function(self):
        # D5: coupling as a function is not built
        e = env("s=coupling(couplerDirectional(),1e9);")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_inductance_function(self):
        # D5: inductance as a function is not built
        e = env("s=inductance(spiralInductor(),1e9);")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_shapes_function(self):
        # D6: shapes as a function is not built
        e = env("s=shapes(pcbComponent());")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_delete_property_access(self):
        # D1: handle access after delete must error
        with self.assertRaises(Exception):
            env("m=microstripLine(); delete(m);"
                " s=m.Width;")

    @unittest.expectedFailure
    def test_pin_cascade_class(self):
        # D1: pcbcascade class name is a labelled guess
        e = env("c=pcbcascade(microstripLine(),"
                "microstripLine()); s=class(c);")
        self.assertEqual(e["s"], "pcbComponent")

    @unittest.expectedFailure
    def test_pin_curved_boolean_exact(self):
        # D6: curved shapes are polygon approximations
        e = env("u=radial('Radius',0.01,'Angle',90)"
                "+radial('Radius',0.01,'Angle',90,"
                "'CenterX',0.02); s=u.Area;")
        np.testing.assert_allclose(
            val(e), [2 * 0.5 * 0.01 ** 2 * math.pi / 2],
            rtol=1e-12)


if __name__ == "__main__":
    unittest.main()
