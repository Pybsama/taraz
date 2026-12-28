#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 809 Simulink Code Inspector compat
(Lane 1).

D1-D8 from fuzz806-fa.md, half-closed honestly in
ext_compat809.py: 3 new documented MathWorks plain
names (the three unbuilt documented names catalogued
in step 806) fixIncompatibilities,
setFollowModelLinks, setTerminateOnIncompatibility,
plus 8 overrides of the step-806 names; this file adds
exactly 3 names.  The step-806 fuzz basket is preserved
exactly and only real measurable behaviour and honest
fields were added.  No success is faked: Opened/
NumChecks/Checked/Inspected/Generated/ReportShown/
ReportWritten/NumPass/NumWarn/NumFail/Fixed/NumFixed
are always 0, no advisor session is opened, no
compatibility check or inspection is run, no
incompatibility is fixed, no code is generated and no
report is written or shown.  The new setters really
store in this process's compat registry (Stored 1) and
checkCompatibility/fixIncompatibilities read it
(HasCompatConfig, NumCompatSettings,
TotalNumSettings).
D1 half: Message plus real texts and on-disk
existence; single outputs stay registry structs
(pinned).  D2 half: real model-file existence; no
session opened (pinned).  D3 half: real DisplayResults
text and compat-registry read; nothing checked
(pinned).  D4 half: real stored top-model value; no
inspection (pinned).  D5 half: real folder existence
and folder/placement texts; no code read (pinned).
D6 half: real folder existence and text; no report
written (pinned).  D7 half: real stored show/generate
values; no report shown, no code generated (pinned).
D8 half: the three plain documented names built and
storing/reading the compat registry; nothing fixed or
inspected (pinned).
Labelled guesses are in the ext_compat809.py docstring.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("fixIncompatibilities setFollowModelLinks "
       "setTerminateOnIncompatibility").split()
OVERRIDES = ("slciadvisor checkCompatibility "
             "setTopModel setCodeFolder "
             "setCodePlacement setReportFolder "
             "setShowReport setGenerateCode").split()
REJECTED = ("fixIncompatibilitieses "
            "setFollowModelLinkss "
            "setTerminateOnIncompatibilities "
            "FixIncompatibilities SetFollowModelLinks "
            "SetTerminateOnIncompatibility "
            "fixincompatibilities setfollowmodellinks "
            "setterminateonincompatibility "
            "fixIncompatibilitie setFollowModelLink "
            "setTerminateOnIncompatibilitie").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    return path.rsplit("/", 1)[-1], path.count("/")


def csum(s):
    return sum(ord(c) for c in s)


class TestCompat809(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 3)
        self.assertEqual(len(OVERRIDES), 8)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_message_and_texts(self):
        e = env(
            "a=slciadvisor('model809none');"
            " c=checkCompatibility('cfg809d1',"
            "'DisplayResults','None');"
            " cf=setCodeFolder('cfg809d1','.');"
            " s=[length(a.Message)>0 a.Opened"
            " a.ModelFileExists"
            " length(c.DisplayResults) c.Checked"
            " c.HasCompatConfig c.NumCompatSettings"
            " c.TotalNumSettings length(cf.Folder)"
            " cf.FolderExists cf.Inspected];")
        np.testing.assert_allclose(
            val(e), [1, 0, 0, 4, 0, 0, 0, 0, 1, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d2_slciadvisor_fields(self):
        e = env(
            "a=slciadvisor('model809none');"
            " s=[a.NumArgs a.ModelLength a.Opened"
            " a.NumChecks a.ModelFileExists"
            " length(a.Message)>0];")
        np.testing.assert_allclose(
            val(e), [1, 12, 0, 0, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_check_compatibility_fields(self):
        e = env(
            "f=setFollowModelLinks('cfg809d3',1);"
            " c=checkCompatibility('cfg809d3',"
            "'DisplayResults','Summary809');"
            " s=[f.Stored f.NumSettings"
            " f.FollowModelLinks f.Inspected"
            " c.HasConfig c.NumSettings"
            " c.HasCompatConfig c.NumCompatSettings"
            " c.TotalNumSettings"
            " length(c.DisplayResults) c.Checked"
            " c.NumPass c.NumWarn c.NumFail];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 1, 0, 0, 0, 1, 1, 1, 10, 0, 0, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d4_topmodel_fields(self):
        e = env(
            "t=setTopModel('cfg809d4',1);"
            " s=[t.NumArgs t.CfgLength t.Value"
            " t.IsTopModel t.Stored t.NumSettings"
            " t.Inspected];")
        np.testing.assert_allclose(
            val(e), [2, 8, 1, 1, 1, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d5_code_location_fields(self):
        e = env(
            "cf=setCodeFolder('cfg809d5','.');"
            " cp=setCodePlacement('cfg809d5',"
            "'place809');"
            " s=[cf.FolderExists length(cf.Folder)"
            " cf.Stored cf.NumSettings cf.Inspected"
            " length(cp.Placement) cp.ValueLength"
            " cp.Stored cp.NumSettings"
            " cp.Inspected];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 1, 0, 8, 8, 1, 2, 0],
            rtol=1e-12, atol=1e-12)

    def test_d6_report_folder_fields(self):
        e = env(
            "rf=setReportFolder('cfg809d6','.');"
            " q=setReportFolder('cfg809d6none',"
            "'dir809none/report809');"
            " s=[rf.FolderExists length(rf.Folder)"
            " rf.ReportWritten rf.Stored"
            " q.FolderExists length(q.Folder)"
            " q.ReportWritten];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 1, 0, 20, 0],
            rtol=1e-12, atol=1e-12)

    def test_d7_show_and_generate_fields(self):
        e = env(
            "sr=setShowReport('cfg809d7',0);"
            " gc=setGenerateCode('cfg809d7',1);"
            " s=[sr.Value sr.ShowReport sr.ReportShown"
            " sr.Stored sr.NumSettings gc.Value"
            " gc.GenerateCode gc.Generated gc.Stored"
            " gc.NumSettings];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 1, 1, 1, 1, 0, 1, 2],
            rtol=1e-12, atol=1e-12)

    def test_d8_plain_names_work(self):
        e = env(
            "f=setFollowModelLinks('cfg809d8',1);"
            " t=setTerminateOnIncompatibility"
            "('cfg809d8',0);"
            " x=fixIncompatibilities('cfg809d8');"
            " c=checkCompatibility('cfg809d8');"
            " s=[f.Stored f.NumSettings"
            " f.FollowModelLinks t.Stored"
            " t.NumSettings"
            " t.TerminateOnIncompatibility"
            " x.HasCompatConfig x.NumCompatSettings"
            " x.Fixed x.NumFixed x.Inspected"
            " c.HasCompatConfig c.NumCompatSettings"
            " c.TotalNumSettings c.Inspected];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 1, 1, 2, 0, 1, 2, 0, 0, 0, 1, 2, 2, 0],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=fixIncompatibilities(); s=h.Fixed;",
                "h=fixIncompatibilities('c809','x809');"
                " s=h.Fixed;",
                "h=fixIncompatibilities(42); s=h.Fixed;",
                "h=setFollowModelLinks('c809');"
                " s=h.Stored;",
                "h=setFollowModelLinks('c809',2);"
                " s=h.Stored;",
                "h=setFollowModelLinks('c809','yes809');"
                " s=h.Stored;",
                "h=setTerminateOnIncompatibility"
                "('c809'); s=h.Stored;",
                "h=setTerminateOnIncompatibility"
                "('c809',[0 1]); s=h.Stored;",
                "h=slciadvisor(); s=h.Opened;",
                "h=checkCompatibility('c809',"
                "'DisplayResults'); s=h.Checked;",
                "h=setTopModel('c809',2); s=h.Stored;",
                "h=setCodeFolder('c809',42);"
                " s=h.Stored;",
                "h=setGenerateCode('c809',-1);"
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

        for seed in (809, 1809, 2809):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                model = "m" + word + "809none"
                cfg = f"cfg{seed}_{case}_{word}"
                top = rng.randint(0, 1)
                show = rng.randint(0, 1)
                gen = rng.randint(0, 1)
                follow = rng.randint(0, 1)
                term = rng.randint(0, 1)
                prefix = rng.choice(
                    ["", "dir809none/", "a/b809none/"])
                code = prefix + "code" + word + "809none"
                place = "place" + word
                report = (prefix + "report" + word
                          + "809none")
                cleaf, cdepth = parts(code)
                pleaf, pdepth = parts(place)
                rleaf, rdepth = parts(report)
                has_disp = rng.random() < 0.5
                disp = rng.choice(["None", "Disp809"])
                eff_disp = disp if has_disp else ""
                # independent closed-form reference;
                # fresh cfg per case, original setters
                # in fixed order (NumSettings 1..6),
                # then the two compat setters
                # (NumSettings 1..2), so the final
                # check reads 6 + 2 = 8 in total
                want = [
                    # slciadvisor(model) override
                    1, len(model), csum(model), 0, 0, 1,
                    0, 1,
                    # setTopModel(cfg,top) override
                    2, len(cfg), top, csum(cfg) + top,
                    1, 1, 0, 1, top,
                    # setCodeFolder(cfg,code) override
                    2, len(cfg), len(code), cdepth,
                    len(cleaf), csum(cfg + code),
                    1, 2, 0, 1, 0, len(code),
                    # setCodePlacement override
                    2, len(cfg), len(place), pdepth,
                    len(pleaf), csum(cfg + place),
                    1, 3, 0, 1, len(place),
                    # setReportFolder override
                    2, len(cfg), len(report), rdepth,
                    len(rleaf), csum(cfg + report),
                    1, 4, 0, 1, 0, len(report),
                    # setShowReport(cfg,show) override
                    2, len(cfg), show, csum(cfg) + show,
                    1, 5, 0, 1, show,
                    # setGenerateCode(cfg,gen) override
                    2, len(cfg), gen, csum(cfg) + gen,
                    1, 6, 0, 1, gen,
                    # setFollowModelLinks (new)
                    2, len(cfg), follow,
                    csum(cfg) + follow,
                    1, 1, 0, 1, follow,
                    # setTerminateOnIncompatibility (new)
                    2, len(cfg), term, csum(cfg) + term,
                    1, 2, 0, 1, term,
                    # fixIncompatibilities (new)
                    1, len(cfg), csum(cfg), 1, 2,
                    0, 0, 0, 1,
                    # checkCompatibility override
                    1 + 2 * bool(has_disp), len(cfg),
                    bool(has_disp), bool(has_disp),
                    len(eff_disp), 1, 6,
                    csum(cfg + eff_disp),
                    0, 0, 0, 0, 0, 1,
                    len(eff_disp), 1, 2, 8,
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
                    " f=setFollowModelLinks("
                    f"'{cfg}',{follow});"
                    " tm=setTerminateOnIncompatibility"
                    f"('{cfg}',{term});"
                    f" x=fixIncompatibilities('{cfg}');"
                    f" c=checkCompatibility('{cfg}'"
                    f"{disp_src});"
                    " s=[a.NumArgs a.ModelLength"
                    " a.Checksum a.Opened a.NumChecks"
                    " a.Simulated a.ModelFileExists"
                    " length(a.Message)>0"
                    " t.NumArgs t.CfgLength t.Value"
                    " t.Checksum t.Stored t.NumSettings"
                    " t.Inspected t.Simulated t.IsTopModel"
                    " cf.NumArgs cf.CfgLength"
                    " cf.ValueLength cf.PathDepth"
                    " cf.LeafLength cf.Checksum cf.Stored"
                    " cf.NumSettings cf.Inspected"
                    " cf.Simulated cf.FolderExists"
                    " length(cf.Folder)"
                    " cp.NumArgs cp.CfgLength"
                    " cp.ValueLength cp.PathDepth"
                    " cp.LeafLength cp.Checksum cp.Stored"
                    " cp.NumSettings cp.Inspected"
                    " cp.Simulated length(cp.Placement)"
                    " rf.NumArgs rf.CfgLength"
                    " rf.ValueLength rf.PathDepth"
                    " rf.LeafLength rf.Checksum rf.Stored"
                    " rf.NumSettings rf.ReportWritten"
                    " rf.Simulated rf.FolderExists"
                    " length(rf.Folder)"
                    " sr.NumArgs sr.CfgLength sr.Value"
                    " sr.Checksum sr.Stored"
                    " sr.NumSettings sr.ReportShown"
                    " sr.Simulated sr.ShowReport"
                    " gc.NumArgs gc.CfgLength gc.Value"
                    " gc.Checksum gc.Stored"
                    " gc.NumSettings gc.Generated"
                    " gc.Simulated gc.GenerateCode"
                    " f.NumArgs f.CfgLength f.Value"
                    " f.Checksum f.Stored f.NumSettings"
                    " f.Inspected f.Simulated"
                    " f.FollowModelLinks"
                    " tm.NumArgs tm.CfgLength tm.Value"
                    " tm.Checksum tm.Stored"
                    " tm.NumSettings tm.Inspected"
                    " tm.Simulated"
                    " tm.TerminateOnIncompatibility"
                    " x.NumArgs x.CfgLength x.Checksum"
                    " x.HasCompatConfig"
                    " x.NumCompatSettings x.Fixed"
                    " x.NumFixed x.Inspected x.Simulated"
                    " c.NumArgs c.CfgLength c.NumOptions"
                    " c.HasDisplayResults"
                    " c.DisplayResultsLength c.HasConfig"
                    " c.NumSettings c.Checksum c.Checked"
                    " c.Inspected c.NumPass c.NumWarn"
                    " c.NumFail c.Simulated"
                    " length(c.DisplayResults)"
                    " c.HasCompatConfig"
                    " c.NumCompatSettings"
                    " c.TotalNumSettings];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz809 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 5000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_d1_return_shape(self):
        e = env("h=checkCompatibility('cfg809');"
                " s=h.Checked;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d2_advisor_open(self):
        e = env("h=slciadvisor('model809');"
                " s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_compatibility_counts(self):
        e = env("h=checkCompatibility('cfg809');"
                " s=h.NumPass;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_d4_topmodel_inspection(self):
        e = env("h=setTopModel('cfg809',1);"
                " s=h.Inspected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d5_code_location(self):
        e = env("h=setCodeFolder('cfg809','code809');"
                " s=h.Inspected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d6_report_folder(self):
        e = env("h=setReportFolder('cfg809',"
                "'report809'); s=h.ReportWritten;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d7_show_and_generate(self):
        e = env("h=setGenerateCode('cfg809',1);"
                " s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d8_fix_and_inspection(self):
        e = env("h=fixIncompatibilities('cfg809');"
                " s=h.Fixed;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
