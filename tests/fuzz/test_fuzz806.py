#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 806 Simulink Code Inspector (Lane 2).

Simulink Code Inspector had zero mentions in
PHASES-fa.md and DOCS-fa.md and was never built.  Twelve
documented plain names counted from official MathWorks
pages and example: slciadvisor, checkCompatibility,
setTopModel, setCodeFolder, setCodePlacement,
setReportFolder, setShowReport, setGenerateCode,
fixIncompatibilities, setFollowModelLinks,
setTerminateOnIncompatibility, inspect.  The first
eleven were absent and inspect was already present;
absence of all eleven verified against mr.BUILTINS
before building (total 6416 at the check, moving with
parallel lanes; this file adds exactly 8).  Above the
eight threshold, so Requirements Toolbox, Simulink
Check and DO Qualification Kit were not assessed.
This step builds the eight core names slciadvisor,
checkCompatibility, setTopModel, setCodeFolder,
setCodePlacement, setReportFolder, setShowReport,
setGenerateCode.  Three more documented plain names
remain absent and unbuilt: fixIncompatibilities,
setFollowModelLinks, setTerminateOnIncompatibility.
Contracts from official MathWorks documentation:
slciadvisor('model_name') opens an SLCI Advisor
session for the open model; checkCompatibility(cfgObj
[,'DisplayResults',value]) checks model compatibility
with code inspection and returns results;
setTopModel(cfgObj,flag) marks the top-level model;
setCodeFolder(cfgObj,folder) and
setCodePlacement(cfgObj,placement) specify the
generated-code location; setReportFolder(cfgObj,
folder), setShowReport(cfgObj,flag) and
setGenerateCode(cfgObj,flag) set the report folder,
automatic report launch and code generation before
inspection.  No dotted name (slci.Configuration)
faked.  No real engine: no advisor session opened, no
compatibility check or inspection run, no code
generated, no report written or shown;
Opened/Checked/Inspected/Generated/ReportShown/
NumPass/NumWarn/NumFail are always 0 and no success
is faked.  A real in-memory state/registry core:
setters really store in this process's registry
(Stored 1, NumSettings counts that configuration's
settings) and checkCompatibility reads that registry
(HasConfig, NumSettings), Simulated 1.  Seeded fuzz
(three seeds) compares against the independent
closed-form reference below.  Deviations D1-D8 in
fuzz806-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("slciadvisor checkCompatibility setTopModel "
         "setCodeFolder setCodePlacement "
         "setReportFolder setShowReport "
         "setGenerateCode").split()
REJECTED = ("Slciadvisor slciadvisors "
            "checkCompatibilities checkcompatibility "
            "setTopModels setCodeFolders "
            "setCodePlacements setReportFolders "
            "setShowReports setGenerateCodes "
            "slciadviso setTopMode").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    return path.rsplit("/", 1)[-1], path.count("/")


def csum(s):
    return sum(ord(c) for c in s)


class TestFuzz806(unittest.TestCase):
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
            "a=slciadvisor('model806');"
            " t=setTopModel('cfgdoc806',1);"
            " cf=setCodeFolder('cfgdoc806',"
            "'dir806/code806');"
            " cp=setCodePlacement('cfgdoc806',"
            "'place806');"
            " rf=setReportFolder('cfgdoc806',"
            "'dir806/report806');"
            " sr=setShowReport('cfgdoc806',0);"
            " gc=setGenerateCode('cfgdoc806',1);"
            " c=checkCompatibility('cfgdoc806',"
            "'DisplayResults','None');"
            " s=[a.NumArgs a.ModelLength a.Checksum"
            " a.Opened a.NumChecks"
            " t.NumArgs t.CfgLength t.Value t.Checksum"
            " t.Stored t.NumSettings t.Inspected"
            " cf.NumArgs cf.CfgLength cf.ValueLength"
            " cf.PathDepth cf.LeafLength cf.Checksum"
            " cf.Stored cf.NumSettings cf.Inspected"
            " cp.NumArgs cp.CfgLength cp.ValueLength"
            " cp.PathDepth cp.LeafLength cp.Checksum"
            " cp.Stored cp.NumSettings cp.Inspected"
            " rf.NumArgs rf.CfgLength rf.ValueLength"
            " rf.PathDepth rf.LeafLength rf.Checksum"
            " rf.Stored rf.NumSettings rf.ReportWritten"
            " sr.NumArgs sr.CfgLength sr.Value"
            " sr.Checksum sr.Stored sr.NumSettings"
            " sr.ReportShown"
            " gc.NumArgs gc.CfgLength gc.Value"
            " gc.Checksum gc.Stored gc.NumSettings"
            " gc.Generated"
            " c.NumArgs c.CfgLength c.NumOptions"
            " c.HasDisplayResults"
            " c.DisplayResultsLength c.HasConfig"
            " c.NumSettings c.Checksum c.Checked"
            " c.Inspected c.NumPass c.NumWarn"
            " c.NumFail];")
        np.testing.assert_allclose(
            val(e),
            [1, 8, 687, 0, 0,
             2, 9, 1, 773, 1, 1, 0,
             2, 9, 14, 1, 7, 1865, 1, 2, 0,
             2, 9, 8, 0, 8, 1447, 1, 3, 0,
             2, 9, 16, 1, 9, 2122, 1, 4, 0,
             2, 9, 0, 772, 1, 5, 0,
             2, 9, 1, 773, 1, 6, 0,
             3, 9, 1, 1, 4, 1, 6, 1172, 0, 0, 0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=slciadvisor(); s=h.Opened;",
                "h=slciadvisor(42); s=h.Opened;",
                "h=checkCompatibility(); s=h.Checked;",
                "h=checkCompatibility('c806',"
                "'DisplayResults'); s=h.Checked;",
                "h=setTopModel('c806'); s=h.Stored;",
                "h=setTopModel('c806',2); s=h.Stored;",
                "h=setTopModel('c806','yes806');"
                " s=h.Stored;",
                "h=setCodeFolder('c806',42);"
                " s=h.Stored;",
                "h=setCodePlacement(42,'p806');"
                " s=h.Stored;",
                "h=setReportFolder('c806','');"
                " s=h.Stored;",
                "h=setShowReport('c806',[0 1]);"
                " s=h.Stored;",
                "h=setGenerateCode('c806',-1);"
                " s=h.Stored;"):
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

        for seed in (806, 1806, 2806):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                model = "m" + word
                cfg = f"cfg{seed}_{case}_{word}"
                top = rng.randint(0, 1)
                show = rng.randint(0, 1)
                gen = rng.randint(0, 1)
                prefix = rng.choice(
                    ["", "dir806/", "a/b806/"])
                code = prefix + "code" + word
                place = "place" + word
                report = prefix + "report" + word
                cleaf, cdepth = parts(code)
                pleaf, pdepth = parts(place)
                rleaf, rdepth = parts(report)
                has_disp = rng.random() < 0.5
                disp = rng.choice(["None", "Disp806"])
                eff_disp = disp if has_disp else ""
                # independent closed-form reference;
                # fresh cfg per case, setters in fixed
                # order, so NumSettings runs 1..6
                want = [
                    # slciadvisor(model)
                    1, len(model), csum(model), 0, 0, 1,
                    # setTopModel(cfg,top)
                    2, len(cfg), top, csum(cfg) + top,
                    1, 1, 0, 1,
                    # setCodeFolder(cfg,code)
                    2, len(cfg), len(code), cdepth,
                    len(cleaf), csum(cfg + code),
                    1, 2, 0, 1,
                    # setCodePlacement(cfg,place)
                    2, len(cfg), len(place), pdepth,
                    len(pleaf), csum(cfg + place),
                    1, 3, 0, 1,
                    # setReportFolder(cfg,report)
                    2, len(cfg), len(report), rdepth,
                    len(rleaf), csum(cfg + report),
                    1, 4, 0, 1,
                    # setShowReport(cfg,show)
                    2, len(cfg), show, csum(cfg) + show,
                    1, 5, 0, 1,
                    # setGenerateCode(cfg,gen)
                    2, len(cfg), gen, csum(cfg) + gen,
                    1, 6, 0, 1,
                    # checkCompatibility(cfg[,disp])
                    1 + 2 * bool(has_disp), len(cfg),
                    bool(has_disp), bool(has_disp),
                    len(eff_disp), 1, 6,
                    csum(cfg + eff_disp),
                    0, 0, 0, 0, 0, 1,
                ]
                disp_src = (
                    f",'DisplayResults','{disp}'"
                    if has_disp else "")
                src_code = (
                    f"a=slciadvisor('{model}');"
                    f" t=setTopModel('{cfg}',{top});"
                    f" cf=setCodeFolder('{cfg}','{code}');"
                    " cp=setCodePlacement("
                    f"'{cfg}','{place}');"
                    " rf=setReportFolder("
                    f"'{cfg}','{report}');"
                    f" sr=setShowReport('{cfg}',{show});"
                    " gc=setGenerateCode("
                    f"'{cfg}',{gen});"
                    f" c=checkCompatibility('{cfg}'"
                    f"{disp_src});"
                    " s=[a.NumArgs a.ModelLength"
                    " a.Checksum a.Opened a.NumChecks"
                    " a.Simulated"
                    " t.NumArgs t.CfgLength t.Value"
                    " t.Checksum t.Stored t.NumSettings"
                    " t.Inspected t.Simulated"
                    " cf.NumArgs cf.CfgLength"
                    " cf.ValueLength cf.PathDepth"
                    " cf.LeafLength cf.Checksum cf.Stored"
                    " cf.NumSettings cf.Inspected"
                    " cf.Simulated"
                    " cp.NumArgs cp.CfgLength"
                    " cp.ValueLength cp.PathDepth"
                    " cp.LeafLength cp.Checksum cp.Stored"
                    " cp.NumSettings cp.Inspected"
                    " cp.Simulated"
                    " rf.NumArgs rf.CfgLength"
                    " rf.ValueLength rf.PathDepth"
                    " rf.LeafLength rf.Checksum rf.Stored"
                    " rf.NumSettings rf.ReportWritten"
                    " rf.Simulated"
                    " sr.NumArgs sr.CfgLength sr.Value"
                    " sr.Checksum sr.Stored"
                    " sr.NumSettings sr.ReportShown"
                    " sr.Simulated"
                    " gc.NumArgs gc.CfgLength gc.Value"
                    " gc.Checksum gc.Stored"
                    " gc.NumSettings gc.Generated"
                    " gc.Simulated"
                    " c.NumArgs c.CfgLength c.NumOptions"
                    " c.HasDisplayResults"
                    " c.DisplayResultsLength c.HasConfig"
                    " c.NumSettings c.Checksum c.Checked"
                    " c.Inspected c.NumPass c.NumWarn"
                    " c.NumFail c.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz806 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented checkCompatibility returns result
        # objects; registry core returns a struct with
        # Checked 0
        e = env("h=checkCompatibility('cfg806');"
                " s=h.Checked;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_slciadvisor_open(self):
        # documented slciadvisor opens the advisor
        # session; Opened is 0
        e = env("h=slciadvisor('model806'); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_compatibility_counts(self):
        # documented checkCompatibility reports pass /
        # warn / fail counts; all are 0
        e = env("h=checkCompatibility('cfg806');"
                " s=h.NumPass;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d4_topmodel_inspection(self):
        # documented setTopModel feeds a real
        # inspection; Inspected is 0
        e = env("h=setTopModel('cfg806',1);"
                " s=h.Inspected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_code_location(self):
        # documented setCodeFolder/setCodePlacement
        # locate real generated code; no code is read
        # and Inspected is 0
        e = env("h=setCodeFolder('cfg806','code806');"
                " s=h.Inspected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_report_folder(self):
        # documented setReportFolder receives the
        # inspection report; ReportWritten is 0
        e = env("h=setReportFolder('cfg806',"
                "'report806'); s=h.ReportWritten;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d7_show_and_generate(self):
        # documented setShowReport/setGenerateCode
        # launch the report and generate code;
        # ReportShown/Generated are 0
        e = env("h=setGenerateCode('cfg806',1);"
                " s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_names(self):
        # documented fixIncompatibilities etc. remain
        # unbuilt and no inspection runs; Inspected
        # is 0
        e = env("h=checkCompatibility('cfg806');"
                " s=h.Inspected;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
