#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 793 Simulink Design Verifier compat
(Lane 1).

D1-D8 from fuzz790-fa.md, half-closed honestly in
ext_compat793.py: 9 new documented MathWorks plain
names (the nine unbuilt documented names catalogued in
step 790; absence verified against mr.BUILTINS at total
6376 before building, moving with parallel lanes; this
file adds exactly 9) sldvreport, sldvruntestopts,
sldvharnessopts, sldvmakefilter, sldvgencov,
sldvgenspreadsheet, sldvtimer, sldvmergedata,
sldvruncgvtest, plus 8 overrides of the step-790 names.
The step-790 fuzz basket is preserved exactly (rerun:
270 cases, 20520 elements, 0 mismatches) and only real
measurable behaviour and honest fields were added.  No
success is faked: Status/Analyzed/Checked/Compatible/
Created/Merged/Logged/Ran/Coverage/Extracted/
Generated/FilterCreated/MergedData/Elapsed are always
0, no formal analysis runs and no analysis result
(test case, proof, design error) is invented.
D1 half: Message plus planned paths and real on-disk
existence; sldvrun two-output [status,files] with
honest status 0 and empty files; single outputs stay
structs (pinned).  D2 half: real model-file and
planned-results existence; no analysis (pinned).
D3 half: real model-file existence; no compatibility
check (pinned).  D4 half: planned harness path and
real harness existence counts; nothing built or merged
(pinned).  D5 half: real root model-file existence;
nothing logged (pinned).  D6 half: documented defaults
as real text (Mode TestGeneration,
ModelCoverageObjectives ConditionDecision), Settable 0,
analytic runtest/harness options; assignment does not
sync ModeCode (pinned).  D7 half: real model/planned-
results/new-model existence, report/filter/coverage/
spreadsheet/timer/mergedata/cgvtest analytic with
honest zeros; nothing simulated, generated or extracted
(pinned).  D8 half: the nine plain documented names
built; dotted sldv.test / sldv.condition /
Sldv.Options absent (pinned).  Labelled guesses are in
the ext_compat793.py docstring.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("sldvreport sldvruntestopts sldvharnessopts "
       "sldvmakefilter sldvgencov sldvgenspreadsheet "
       "sldvtimer sldvmergedata sldvruncgvtest").split()
OVERRIDES = ("sldvoptions sldvrun sldvcompat "
             "sldvmakeharness sldvmergeharness "
             "sldvlogsignals sldvruntest "
             "sldvextract").split()
REJECTED = ("Sldvreport sldvReport sldvruntestOpts "
            "sldvharnessOpts sldvmakeFilter sldvgenCov "
            "sldvgenspreadSheet sldvTimer sldvmergeData "
            "sldvruncgvTest sldvreports sldvtimers "
            "Sldvrun sldvOptions sldvCompat "
            "sldvExtract").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def csum(s):
    return sum(ord(c) for c in s)


class TestCompat793(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 9)
        self.assertEqual(len(OVERRIDES), 8)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 16)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_message_and_existence(self):
        e = env(
            "r=sldvrun('demo793none');"
            " [st,files]=sldvrun('demo793none');"
            " rp=sldvreport('mr.py');"
            " md=sldvmergedata('mr.py','none793.mat');"
            " mh=sldvmakeharness('demo793none');"
            " s=[length(r.Message)>0 r.ModelFileExists"
            " length(r.PlannedResultsDir)"
            " r.ResultsDirExists st length(files)"
            " rp.DataFileExists length(rp.PlannedReport)"
            " rp.Generated md.ExistingFiles md.NumFiles"
            " md.MergedData length(mh.PlannedHarness)"
            " mh.HarnessFileExists mh.Created];")
        np.testing.assert_allclose(
            val(e),
            [1, 0, len("sldv_output/demo793none"), 0,
             0, 0, 1, len("mr_report.html"), 0,
             1, 2, 0, len("demo793none_harness"), 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d2_run_fields(self):
        e = env(
            "o=sldvoptions('demo793none');"
            " r=sldvrun('demo793none',o,1);"
            " s=[r.Status r.Analyzed r.ShowUI r.HasOpts"
            " r.ModelFileExists r.ResultsDirExists"
            " length(r.Message)>0];")
        np.testing.assert_allclose(
            val(e), [0, 0, 1, 1, 0, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_compat_fields(self):
        e = env(
            "c=sldvcompat('demo793none/ctrl793');"
            " s=[c.Checked c.Compatible c.Status"
            " c.ModelFileExists length(c.Message)>0"
            " c.PathDepth];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 0, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d4_harness_fields(self):
        e = env(
            "mh=sldvmakeharness('demo793none');"
            " mg=sldvmergeharness('a793none_harness',"
            "'b793none_harness');"
            " s=[mh.Created mh.HarnessLength"
            " length(mh.PlannedHarness) mg.Merged"
            " mg.ExistingHarnesses mg.NumHarnesses];")
        np.testing.assert_allclose(
            val(e),
            [0, len("demo793none_harness"),
             len("demo793none_harness"), 0, 0, 2],
            rtol=1e-12, atol=1e-12)

    def test_d5_log_fields(self):
        e = env(
            "lg=sldvlogsignals('demo793none/ctrl793');"
            " s=[lg.Logged lg.NumSignals"
            " lg.ModelFileExists lg.PathDepth"
            " length(lg.Message)>0];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d6_options_defaults_text(self):
        e = env(
            "o=sldvoptions();"
            " ro=sldvruntestopts('cov793',1,'log793',0);"
            " ho=sldvharnessopts('src793',1);"
            " s=[length(o.Mode)"
            " length(o.ModelCoverageObjectives)"
            " o.Settable o.ModeCode o.MaxProcessTime"
            " ro.NumPairs ro.Settable ho.NumPairs"
            " ho.Settable];")
        np.testing.assert_allclose(
            val(e),
            [len("TestGeneration"),
             len("ConditionDecision"), 0, 1, 300,
             2, 0, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d7_new_names(self):
        e = env(
            "rp=sldvreport('data793none.mat');"
            " mf=sldvmakefilter('demo793none');"
            " gc=sldvgencov('demo793none',rp);"
            " gs=sldvgenspreadsheet('data793none.mat');"
            " tm=sldvtimer('demo793none');"
            " md=sldvmergedata('a793none.mat',"
            "'b793none.mat','c793none.mat');"
            " cg=sldvruncgvtest('demo793none');"
            " rt=sldvruntest('demo793none',rp);"
            " ex=sldvextract('demo793none/ctrl793',"
            "'new793none');"
            " s=[rp.Generated rp.DataFileExists"
            " length(rp.PlannedReport) mf.FilterCreated"
            " length(mf.PlannedFilter) mf.FilterExists"
            " gc.Generated gc.Coverage gc.HasData"
            " gs.Generated length(gs.PlannedSpreadsheet)"
            " gs.SpreadsheetExists tm.Elapsed"
            " tm.ModelLength md.NumFiles"
            " md.ExistingFiles md.MergedData cg.Ran"
            " cg.Coverage rt.Ran rt.Coverage"
            " rt.ModelFileExists ex.Extracted"
            " ex.NewModelFileExists];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, len("data793none_report.html"),
             0, len("demo793none_filter.cvf"), 0,
             0, 0, 1,
             0, len("data793none_testcases.xlsx"), 0,
             0, len("demo793none"), 3, 0, 0, 0, 0,
             0, 0, 0, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d8_plain_names_work(self):
        # the nine documented plain names run; dotted
        # API stays absent (pinned below)
        e = env(
            "a=sldvreport('d793.mat');"
            " b=sldvruntestopts(); c=sldvharnessopts();"
            " d=sldvmakefilter('demo793');"
            " f=sldvgencov('demo793');"
            " g=sldvgenspreadsheet('d793.mat');"
            " h=sldvtimer();"
            " i=sldvmergedata('a793.mat','b793.mat');"
            " j=sldvruncgvtest('demo793');"
            " s=[a.Generated b.NumPairs c.NumPairs"
            " d.FilterCreated f.Generated g.Generated"
            " h.Elapsed i.NumFiles j.Ran];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 0, 0, 0, 0, 2, 0],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=sldvreport(); s=h.Generated;",
                "h=sldvreport(42); s=h.Generated;",
                "h=sldvruntestopts('k793'); s=h.NumPairs;",
                "h=sldvruntestopts(42,1); s=h.NumPairs;",
                "h=sldvharnessopts('k793');"
                " s=h.NumPairs;",
                "h=sldvmakefilter(); s=h.FilterCreated;",
                "h=sldvmakefilter('m793','data793');"
                " s=h.FilterCreated;",
                "h=sldvgencov(); s=h.Generated;",
                "h=sldvgenspreadsheet(); s=h.Generated;",
                "h=sldvtimer('a793','b793'); s=h.Elapsed;",
                "h=sldvmergedata('a793.mat');"
                " s=h.MergedData;",
                "h=sldvmergedata('a793.mat',42);"
                " s=h.MergedData;",
                "h=sldvruncgvtest(); s=h.Ran;",
                "h=sldvrun('demo793','opts793');"
                " s=h.Status;"):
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

        for seed in (793, 1793, 2793):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                model = "m" + word + "793none"
                data = word + "793none.mat"
                base = word + "793none"
                pairs = rng.randint(0, 2)
                n_files = rng.randint(2, 3)
                files = [f"f{i}" + word + "793none.mat"
                         for i in range(n_files)]
                keys = [f"k{i}" + word
                        for i in range(pairs)]
                # independent closed-form reference
                want = [
                    # sldvrun + sldvoptions overrides
                    0, 0, 0,
                    len("sldv_output/" + model), 0,
                    len("TestGeneration"),
                    len("ConditionDecision"), 0, 300,
                    # sldvreport / spreadsheet
                    0, 0, len(base + "_report.html"),
                    csum(data),
                    0, len(base + "_testcases.xlsx"),
                    # options pair counts
                    pairs, 0, pairs, 0,
                    # filter / gencov / timer
                    len(model + "_filter.cvf"), 0, 0,
                    1, 0, 0, 0, len(model),
                    # mergedata / cgvtest / harness
                    n_files, 0, 0,
                    sum(len(f) for f in files),
                    csum("".join(files)),
                    0, 0,
                    len(model + "_harness"), 0, 0,
                    0, 0,
                ]
                pair_src = ",".join(
                    f"'{k}',1" for k in keys)
                md_src = ",".join(f"'{f}'" for f in files)
                src_code = (
                    f"r=sldvrun('{model}');"
                    f" o=sldvoptions('{model}');"
                    f" rp=sldvreport('{data}');"
                    f" gs=sldvgenspreadsheet('{data}');"
                    f" ro=sldvruntestopts({pair_src});"
                    f" ho=sldvharnessopts({pair_src});"
                    f" mf=sldvmakefilter('{model}');"
                    f" gc=sldvgencov('{model}',rp);"
                    f" tm=sldvtimer('{model}');"
                    f" md=sldvmergedata({md_src});"
                    f" cg=sldvruncgvtest('{model}');"
                    f" mh=sldvmakeharness('{model}');"
                    f" mg=sldvmergeharness("
                    f"'{model}_harness',"
                    f"'{word}793none_harness');"
                    " s=[r.Status r.Analyzed"
                    " r.ModelFileExists"
                    " length(r.PlannedResultsDir)"
                    " r.ResultsDirExists length(o.Mode)"
                    " length(o.ModelCoverageObjectives)"
                    " o.Settable o.MaxProcessTime"
                    " rp.Generated rp.DataFileExists"
                    " length(rp.PlannedReport) rp.Checksum"
                    " gs.Generated"
                    " length(gs.PlannedSpreadsheet)"
                    " ro.NumPairs ro.Settable"
                    " ho.NumPairs ho.Settable"
                    " length(mf.PlannedFilter)"
                    " mf.FilterCreated mf.FilterExists"
                    " gc.HasData gc.Generated gc.Coverage"
                    " tm.Elapsed tm.ModelLength"
                    " md.NumFiles md.ExistingFiles"
                    " md.MergedData md.TotalLength"
                    " md.Checksum cg.Ran cg.Coverage"
                    " length(mh.PlannedHarness)"
                    " mh.HarnessFileExists mh.Created"
                    " mg.ExistingHarnesses mg.Merged];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz793 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 5000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_d1_return_shape(self):
        e = env("st=sldvrun('demo793'); s=st;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d2_real_analysis(self):
        e = env("o=sldvoptions();"
                " h=sldvrun('demo793',o,1);"
                " s=h.Analyzed;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_compat_check(self):
        e = env("h=sldvcompat('demo793'); s=h.Checked;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d4_harness_build_merge(self):
        e = env("h=sldvmakeharness('demo793');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d5_signal_logging(self):
        e = env("h=sldvlogsignals('demo793/ctrl793');"
                " s=h.Logged;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d6_options_settable(self):
        e = env("o=sldvoptions();"
                " o.Mode='PropertyProving';"
                " s=o.ModeCode;")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_pin_d7_runtest_extract(self):
        e = env("d=sldvlogsignals('demo793/ctrl793');"
                " h=sldvruntest('demo793',d); s=h.Ran;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d8_dotted_api(self):
        e = env("s=sldv.test(1);")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
