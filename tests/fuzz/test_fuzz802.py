#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 802 Embedded Coder (Lane 2).

Candidates checked: Stateflow closed at step 666,
SimEvents at 662, HDL Coder at 678; Simulink Test and
Powertrain Blockset only in earlier rejections;
Aerospace Blockset / Vehicle Dynamics Blockset /
Simscape Fluids / Simscape Driveline are mostly blocks
with too few plain documented names; Simulink Desktop
Real-Time gave only seven absent plain names
(sldrtkernel, rtwho, sldrtconfigset, createTimer,
loadExecutable, loadDriver, sldrtlib; stop/wait already
present, SLDRT.run and RT.* dotted), below the eight
threshold.  Embedded Coder had zero mentions in
PHASES-fa.md and DOCS-fa.md and was never built.  22
documented absent plain names counted from official
MathWorks pages, this step builds the eight core names
slbuild, packNGo, codebuild, rtwrebuild,
rtw_precompile_libs, addSignal, getSignal, getState.
Absence of all 22 verified against mr.BUILTINS before
building (total 6403 at the check, moving with parallel
lanes; this file adds exactly 8).  Fourteen more
documented plain names remain absent and unbuilt:
getFunction, setFunction, removeSignal, setSignal,
setState, getDataStore, setDataStore, getInport,
getOutport, getModelParameter, getDataDefault,
getFunctionDefault, setFunctionDefault,
getDeploymentType.  Contracts from official MathWorks
pages: slbuild(model[,buildSpec]) builds a standalone
or model-reference target; packNGo(buildInfo
[,Name,Value]) packages generated code in a ZIP for
relocation; codebuild(buildFolder[,Name,Value])
compiles and links generated code; rtwrebuild(model)
rebuilds generated code; rtw_precompile_libs(model,
build_spec) builds model libraries without building
the model; addSignal(cm,portHandle) adds a block
output signal to model code mappings;
getSignal(cm,portHandle[,property]) and
getState(cm,blockPath[,property]) return code and
calibration configuration.  No dotted name
(coder.mapping.* / RTW.* / coder.make.*) faked.  No
real engine: no code generated, compiled, packaged or
rebuilt, no library built, no signal added to mappings,
no configuration read; Built/Generated/Packaged/
Compiled/Linked/Rebuilt/NumLibraries/NumFiles/
NumProducts/Added/NumSignals/Known/ValueLength are
always 0 and no success is faked.  An in-memory
analytic core (name/path/option-pair/port parsing,
Simulated 1).  Seeded fuzz (three seeds) compares
against the independent closed-form reference below.
Deviations D1-D8 in fuzz802-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("slbuild packNGo codebuild rtwrebuild "
         "rtw_precompile_libs addSignal getSignal "
         "getState").split()
REJECTED = ("Slbuild slbuilds packngo packNGos "
            "codebuilds rtwrebuilds rtw_precompile_lib "
            "addSignals getSignals getStates slbuil "
            "packN").split()
SPECS = ("StandaloneCoderTarget",
         "ModelReferenceSimTarget",
         "ModelReferenceCoderTarget", "CleanTopModel")


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    depth = path.count("/")
    leaf = path.rsplit("/", 1)[-1]
    if "." in leaf[1:]:
        base, ext = leaf.rsplit(".", 1)
    else:
        base, ext = leaf, ""
    return leaf, base, ext, depth


def csum(s):
    return sum(ord(c) for c in s)


class TestFuzz802(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 8)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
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
        e = env(
            "b=slbuild('model802');"
            " p=packNGo('dir802/build802','packType',"
            "'hierarchical','fileName','zip802');"
            " c=codebuild('dir802/build802',"
            "'BuildMethod','cmake');"
            " r=rtwrebuild('model802');"
            " l=rtw_precompile_libs('model802',"
            "'spec802');"
            " a=addSignal('cm802',[1 2]);"
            " g=getSignal('cm802',1,'StorageClass');"
            " t=getState('cm802','model802/Int802',"
            "'MeasurementService');"
            " s=[b.NumArgs b.ModelLength b.SpecLength"
            " b.IsKnownSpec b.Checksum b.Built"
            " b.Generated"
            " p.NumArgs p.NumOptions p.PathLength"
            " p.PathDepth p.LeafLength p.BaseLength"
            " p.ExtLength p.IsHierarchical"
            " p.HasFileName p.Checksum p.Packaged"
            " p.NumFiles"
            " c.NumArgs c.NumOptions c.PathLength"
            " c.PathDepth c.LeafLength c.HasBuildMethod"
            " c.HasBuildVariant c.Checksum c.Compiled"
            " c.Linked c.NumProducts"
            " r.NumArgs r.ModelLength r.Checksum"
            " r.Rebuilt r.Built"
            " l.NumArgs l.ModelLength l.SpecLength"
            " l.NumSpecFields l.Checksum l.Built"
            " l.NumLibraries"
            " a.NumArgs a.CmLength a.PortLength"
            " a.NumPorts a.Checksum a.Added"
            " a.NumSignals"
            " g.NumArgs g.CmLength g.ElemLength"
            " g.NumElems g.PropLength g.HasProp"
            " g.Checksum g.Known g.ValueLength"
            " g.NumSignals"
            " t.NumArgs t.CmLength t.ElemLength"
            " t.NumElems t.PropLength t.HasProp"
            " t.Checksum t.Known t.ValueLength"
            " t.NumStates];")
        np.testing.assert_allclose(
            val(e),
            [1, 8, 21, 1, 2824, 0, 0,
             5, 2, 15, 1, 8, 8, 0, 1, 1, 1202, 0, 0,
             3, 1, 15, 1, 8, 1, 0, 1202, 0, 0, 0,
             1, 8, 683, 0, 0,
             2, 8, 7, 1, 1264, 0, 0,
             2, 5, 0, 2, 362, 0, 0,
             3, 5, 0, 1, 12, 1, 1589, 0, 0, 0,
             3, 5, 15, 1, 18, 1, 3424, 0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=slbuild(); s=h.Built;",
                "h=slbuild(42); s=h.Built;",
                "h=slbuild('m802','s802','x802');"
                " s=h.Built;",
                "h=packNGo(); s=h.Packaged;",
                "h=packNGo(42); s=h.Packaged;",
                "h=packNGo('b802','packType');"
                " s=h.Packaged;",
                "h=codebuild(); s=h.Compiled;",
                "h=codebuild(42); s=h.Compiled;",
                "h=codebuild('b802','BuildMethod');"
                " s=h.Compiled;",
                "h=rtwrebuild(); s=h.Rebuilt;",
                "h=rtwrebuild(42); s=h.Rebuilt;",
                "h=rtw_precompile_libs('m802');"
                " s=h.Built;",
                "h=addSignal('cm802'); s=h.Added;",
                "h=getSignal('cm802'); s=h.Known;",
                "h=getState('cm802','m802/I802',42);"
                " s=h.Known;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        for seed in (802, 1802, 2802):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                model = "m" + word
                spec = rng.choice(
                    SPECS + ("Custom802",))
                has_spec = rng.random() < 0.5
                eff_spec = spec if has_spec else SPECS[0]
                prefix = rng.choice(
                    ["", "dir802/", "a/b802/"])
                folder = prefix + "build" + word
                leaf, base, ext, depth = parts(folder)
                pack = rng.choice(
                    ["flat", "hierarchical"])
                method = rng.choice(
                    ["cmake", "CMake", "gcc802"])
                nport = rng.randint(1, 4)
                ports = " ".join(
                    str(i + 1) for i in range(nport))
                prop = rng.choice(
                    ["StorageClass", "Identifier",
                     "MeasurementService"])
                block = model + "/Int" + word
                cm = "cm" + word
                # independent closed-form reference
                want = [
                    # slbuild(model[,spec])
                    1 + bool(has_spec), len(model),
                    len(eff_spec), eff_spec in SPECS,
                    csum(model + eff_spec), 0, 0, 1,
                    # packNGo(folder,'packType',pack)
                    3, 1, len(folder), depth, len(leaf),
                    len(base), len(ext),
                    pack == "hierarchical", 0,
                    csum(folder), 0, 0, 1,
                    # codebuild(folder,'BuildMethod',m)
                    3, 1, len(folder), depth, len(leaf),
                    1, 0, csum(folder), 0, 0, 0, 1,
                    # rtwrebuild(model)
                    1, len(model), csum(model), 0, 0, 1,
                    # rtw_precompile_libs(model,'spec')
                    2, len(model), 4, 1,
                    csum(model + "spec"), 0, 0, 1,
                    # addSignal(cm,[ports])
                    2, len(cm), 0, nport, csum(cm),
                    0, 0, 1,
                    # getSignal(cm,1,prop)
                    3, len(cm), 0, 1, len(prop), 1,
                    csum(cm + prop), 0, 0, 0, 1,
                    # getState(cm,block,prop)
                    3, len(cm), len(block), 1,
                    len(prop), 1,
                    csum(cm + block + prop), 0, 0, 0, 1,
                ]
                spec_src = f",'{spec}'" if has_spec else ""
                src_code = (
                    f"b=slbuild('{model}'{spec_src});"
                    f" p=packNGo('{folder}','packType',"
                    f"'{pack}');"
                    f" c=codebuild('{folder}',"
                    f"'BuildMethod','{method}');"
                    f" r=rtwrebuild('{model}');"
                    " l=rtw_precompile_libs("
                    f"'{model}','spec');"
                    f" a=addSignal('{cm}',[{ports}]);"
                    f" g=getSignal('{cm}',1,'{prop}');"
                    f" t=getState('{cm}','{block}',"
                    f"'{prop}');"
                    " s=[b.NumArgs b.ModelLength"
                    " b.SpecLength b.IsKnownSpec"
                    " b.Checksum b.Built b.Generated"
                    " b.Simulated"
                    " p.NumArgs p.NumOptions p.PathLength"
                    " p.PathDepth p.LeafLength"
                    " p.BaseLength p.ExtLength"
                    " p.IsHierarchical p.HasFileName"
                    " p.Checksum p.Packaged p.NumFiles"
                    " p.Simulated"
                    " c.NumArgs c.NumOptions c.PathLength"
                    " c.PathDepth c.LeafLength"
                    " c.HasBuildMethod c.HasBuildVariant"
                    " c.Checksum c.Compiled c.Linked"
                    " c.NumProducts c.Simulated"
                    " r.NumArgs r.ModelLength r.Checksum"
                    " r.Rebuilt r.Built r.Simulated"
                    " l.NumArgs l.ModelLength l.SpecLength"
                    " l.NumSpecFields l.Checksum l.Built"
                    " l.NumLibraries l.Simulated"
                    " a.NumArgs a.CmLength a.PortLength"
                    " a.NumPorts a.Checksum a.Added"
                    " a.NumSignals a.Simulated"
                    " g.NumArgs g.CmLength g.ElemLength"
                    " g.NumElems g.PropLength g.HasProp"
                    " g.Checksum g.Known g.ValueLength"
                    " g.NumSignals g.Simulated"
                    " t.NumArgs t.CmLength t.ElemLength"
                    " t.NumElems t.PropLength t.HasProp"
                    " t.Checksum t.Known t.ValueLength"
                    " t.NumStates t.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz802 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented getSignal/getState return real
        # configuration values; analytic core returns
        # structs with Known 0
        e = env("h=getSignal('cm802',1,"
                "'StorageClass'); s=h.Known;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_slbuild_generation(self):
        # documented slbuild generates and builds code;
        # Built/Generated are 0
        e = env("h=slbuild('model802'); s=h.Built;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_packngo_zip(self):
        # documented packNGo writes a ZIP of generated
        # code; Packaged/NumFiles are 0
        e = env("h=packNGo('build802'); s=h.Packaged;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_codebuild_compile(self):
        # documented codebuild compiles and links;
        # Compiled/Linked are 0
        e = env("h=codebuild('build802');"
                " s=h.Compiled;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_rtwrebuild(self):
        # documented rtwrebuild rebuilds generated
        # code; Rebuilt is 0
        e = env("h=rtwrebuild('model802');"
                " s=h.Rebuilt;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_precompile_libs(self):
        # documented rtw_precompile_libs builds model
        # libraries; NumLibraries is 0
        e = env("h=rtw_precompile_libs('model802',"
                "'spec802'); s=h.NumLibraries;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d7_addsignal_mapping(self):
        # documented addSignal adds the signal to code
        # mappings; Added/NumSignals are 0
        e = env("h=addSignal('cm802',1); s=h.Added;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_and_getstate(self):
        # documented getFunction etc. remain unbuilt
        # and getState reads no real configuration;
        # Known is 0
        e = env("h=getState('cm802','model802/Int802',"
                "'MeasurementService'); s=h.Known;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
