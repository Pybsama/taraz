#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 790 Simulink Design Verifier (Lane 2).

Candidates evaluated: Simulink Coverage was closed in
step 734; Simulink Test, Requirements Toolbox and
System Composer are mostly dotted surfaces (sltest.*,
slreq.*, systemcomposer.*) and MATLAB Test is mostly
dotted plus generic methods (matlabtest.*, build,
execute -- execute already in core); all five honestly
rejected, no dotted or undocumented name faked.  Pivoted
to Simulink Design Verifier, zero mentions in
PHASES-fa.md and never fuzzed: 17 documented absent
plain names counted, this step builds the eight core
names sldvoptions, sldvrun, sldvcompat,
sldvmakeharness, sldvmergeharness, sldvlogsignals,
sldvruntest, sldvextract.  Absence of all eight verified
against mr.BUILTINS before building (total 6362 at the
check, moving with parallel lanes; this file adds
exactly 8).  Nine more documented plain names remain
absent and unbuilt: sldvreport, sldvruntestopts,
sldvharnessopts, sldvmakefilter, sldvgencov,
sldvgenspreadsheet, sldvtimer, sldvmergedata,
sldvruncgvtest.  Contracts from official MathWorks
pages: sldvoptions with no argument or a model name
builds an options object with documented defaults Mode
TestGeneration, MaxProcessTime 300,
ModelCoverageObjectives ConditionDecision,
MaxTestCaseSteps 10000; sldvrun with no argument or
model/options/showUI/startCov runs analysis returning
status; sldvcompat checks model compatibility;
sldvmakeharness builds a <model>_harness model from a
model and logged data; sldvmergeharness merges harness
models; sldvlogsignals logs subsystem input port
values; sldvruntest simulates a model with test data;
sldvextract extracts a subsystem into a new model.
Dotted candidates honestly rejected and catalogued in
D8, none faked: sldv.test, sldv.condition,
Sldv.Options and any related sltest.*, slreq.*,
systemcomposer.*, matlabtest.*.  No real engine: no
analysis runs, no model is read, built, merged or
simulated, no signal is logged;
Status/Analyzed/Checked/Compatible/Created/Merged/
Logged/Ran/Coverage/Extracted are always 0 and no
success is faked.  An in-memory analytic core
(path/leaf/flag/option parsing, Simulated 1).  Seeded
fuzz (three seeds) compares against the independent
closed-form reference below.  Deviations D1-D8 in
fuzz790-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("sldvoptions sldvrun sldvcompat "
         "sldvmakeharness sldvmergeharness "
         "sldvlogsignals sldvruntest "
         "sldvextract").split()
REJECTED = ("Sldvrun sldvRun sldvoption sldvOptions "
            "sldvCompat sldvmakeHarness "
            "sldvmergeHarness sldvlogSignals "
            "sldvrunTest sldvExtract sldvruns "
            "sldvmakeharnes").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    depth = path.count("/")
    leaf = path.rsplit("/", 1)[-1]
    base = leaf.rsplit(".", 1)[0] if "." in leaf[1:] \
        else leaf
    return leaf, base, depth


def csum(s):
    return sum(ord(c) for c in s)


class TestFuzz790(unittest.TestCase):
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
            "o0=sldvoptions();"
            " o1=sldvoptions('demo790');"
            " r0=sldvrun();"
            " r1=sldvrun('demo790',o1,1);"
            " r2=sldvrun('demo790',o1,0,[]);"
            " c1=sldvcompat('demo790');"
            " c2=sldvcompat('demo790/ctrl790',o1);"
            " lg=sldvlogsignals('demo790/ctrl790');"
            " h1=sldvmakeharness('demo790',lg);"
            " h2=sldvmakeharness('demo790');"
            " mg=sldvmergeharness('a790_harness',"
            "'b790_harness','c790_harness');"
            " rt=sldvruntest('demo790',lg);"
            " rt2=sldvruntest('demo790',lg,o1);"
            " ex=sldvextract('demo790/ctrl790',"
            "'new790');"
            " ex2=sldvextract('demo790/ctrl790');"
            " s=[o0.NumArgs o0.HasModel o0.ModeCode"
            " o0.ModeLength o0.MaxProcessTime"
            " o0.CoverageLength o0.MaxTestCaseSteps"
            " o1.HasModel o1.ModelLength"
            " r0.NumArgs r0.HasModel r0.Status"
            " r1.NumArgs r1.HasOpts r1.ShowUI"
            " r1.HasStartCov r1.Analyzed"
            " r2.ShowUI r2.HasStartCov"
            " c1.NumArgs c1.HasOpts c1.Checked"
            " c1.Compatible c2.HasOpts c2.PathDepth"
            " lg.PathLength lg.PathDepth lg.LeafLength"
            " lg.NumSignals lg.Logged"
            " h1.NumArgs h1.HasData h1.HarnessLength"
            " h1.Created h2.HasData"
            " mg.NumHarnesses mg.TotalLength mg.Merged"
            " rt.NumArgs rt.HasData rt.HasOpts rt.Ran"
            " rt.Coverage rt2.HasOpts"
            " ex.NumArgs ex.PathDepth ex.HasNewModel"
            " ex.NewModelLength ex.Extracted"
            " ex2.HasNewModel ex2.NewModelLength];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 1, 14, 300, 17, 10000, 1, 7,
             0, 0, 0, 3, 1, 1, 0, 0, 0, 0,
             1, 0, 0, 0, 1, 1,
             15, 1, 7, 0, 0,
             2, 1, 15, 0, 0,
             3, 36, 0,
             2, 1, 0, 0, 0, 1,
             2, 1, 1, 6, 0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=sldvoptions('a790','b790');"
                " s=h.ModeCode;",
                "h=sldvoptions(42); s=h.ModeCode;",
                "h=sldvrun('demo790','opts790');"
                " s=h.Status;",
                "h=sldvrun('demo790',sldvoptions,2);"
                " s=h.Status;",
                "h=sldvcompat(); s=h.Checked;",
                "h=sldvcompat(42); s=h.Checked;",
                "h=sldvmakeharness(); s=h.Created;",
                "h=sldvmakeharness('demo790','data790');"
                " s=h.Created;",
                "h=sldvmergeharness('a790_harness');"
                " s=h.Merged;",
                "h=sldvmergeharness('a790_harness',42);"
                " s=h.Merged;",
                "h=sldvlogsignals(); s=h.Logged;",
                "h=sldvlogsignals(42); s=h.Logged;",
                "h=sldvruntest('demo790'); s=h.Ran;",
                "h=sldvruntest('demo790','data790');"
                " s=h.Ran;",
                "h=sldvextract(); s=h.Extracted;",
                "h=sldvextract('demo790/ctrl790',42);"
                " s=h.Extracted;"):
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

        for seed in (790, 1790, 2790):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                prefix = rng.choice(
                    ["", "dir790/", "a/b790/"])
                model = prefix + "m" + word
                ctrl = model + "/c" + word
                opts_model = rng.randint(0, 1)
                show_ui = rng.randint(0, 1)
                compat_opts = rng.randint(0, 1)
                harness_data = rng.randint(0, 1)
                n_harness = rng.randint(2, 3)
                runtest_opts = rng.randint(0, 1)
                extract_new = rng.randint(0, 1)
                new_model = "n" + word
                harnesses = [f"h{i}" + word + "_harness"
                             for i in range(n_harness)]
                # independent closed-form reference
                mleaf, _, mdepth = parts(model)
                cleaf, cbase, cdepth = parts(ctrl)
                o_model = model if opts_model else ""
                want = [
                    # sldvoptions([model])
                    opts_model, opts_model,
                    len(o_model), 1, 14, 300, 17, 10000,
                    csum(o_model), 1,
                    # sldvrun(model, o, showUI)
                    3, 1, len(model), 1, show_ui, 0,
                    mdepth, csum(model), 0, 0, 1,
                    # sldvcompat(model [, o])
                    1 + compat_opts, len(model),
                    compat_opts, mdepth, csum(model),
                    0, 0, 0, 1,
                    # sldvmakeharness(model [, lg])
                    1 + harness_data, len(model),
                    len(mleaf), harness_data, 0,
                    len(mleaf) + 8, mdepth,
                    csum(model), 0, 1,
                    # sldvmergeharness(h...)
                    n_harness, n_harness,
                    sum(len(h) for h in harnesses),
                    len(harnesses[0]),
                    len(harnesses[-1]),
                    csum("".join(harnesses)), 0, 1,
                    # sldvlogsignals(ctrl)
                    1, len(ctrl), cdepth, len(cleaf),
                    len(cbase), csum(ctrl), 0, 0, 1,
                    # sldvruntest(model, lg [, o])
                    2 + runtest_opts, len(model),
                    len(mleaf), 1, runtest_opts, mdepth,
                    csum(model), 0, 0, 1,
                    # sldvextract(ctrl [, new])
                    1 + extract_new, len(ctrl), cdepth,
                    len(cleaf), extract_new,
                    len(new_model) if extract_new else 0,
                    csum(ctrl + (new_model
                                 if extract_new
                                 else "")),
                    0, 1,
                ]
                o_src = f"'{model}'" if opts_model else ""
                c_src = ",o" if compat_opts else ""
                h_src = ",lg" if harness_data else ""
                mg_src = ",".join(f"'{h}'"
                                  for h in harnesses)
                rt_src = ",o" if runtest_opts else ""
                ex_src = f",'{new_model}'" \
                    if extract_new else ""
                src_code = (
                    f"o=sldvoptions({o_src});"
                    f" lg=sldvlogsignals('{ctrl}');"
                    f" r=sldvrun('{model}',o,{show_ui});"
                    f" c=sldvcompat('{model}'{c_src});"
                    f" h=sldvmakeharness('{model}'"
                    f"{h_src});"
                    f" mg=sldvmergeharness({mg_src});"
                    f" rt=sldvruntest('{model}',lg"
                    f"{rt_src});"
                    f" ex=sldvextract('{ctrl}'{ex_src});"
                    " s=[o.NumArgs o.HasModel"
                    " o.ModelLength o.ModeCode"
                    " o.ModeLength o.MaxProcessTime"
                    " o.CoverageLength o.MaxTestCaseSteps"
                    " o.Checksum o.Simulated"
                    " r.NumArgs r.HasModel r.ModelLength"
                    " r.HasOpts r.ShowUI r.HasStartCov"
                    " r.PathDepth r.Checksum r.Status"
                    " r.Analyzed r.Simulated"
                    " c.NumArgs c.ModelLength c.HasOpts"
                    " c.PathDepth c.Checksum c.Status"
                    " c.Checked c.Compatible c.Simulated"
                    " h.NumArgs h.ModelLength h.LeafLength"
                    " h.HasData h.HasOpts h.HarnessLength"
                    " h.PathDepth h.Checksum h.Created"
                    " h.Simulated"
                    " mg.NumArgs mg.NumHarnesses"
                    " mg.TotalLength mg.FirstLength"
                    " mg.LastLength mg.Checksum mg.Merged"
                    " mg.Simulated"
                    " lg.NumArgs lg.PathLength"
                    " lg.PathDepth lg.LeafLength"
                    " lg.BaseLength lg.Checksum"
                    " lg.NumSignals lg.Logged lg.Simulated"
                    " rt.NumArgs rt.ModelLength"
                    " rt.LeafLength rt.HasData rt.HasOpts"
                    " rt.PathDepth rt.Checksum rt.Ran"
                    " rt.Coverage rt.Simulated"
                    " ex.NumArgs ex.PathLength"
                    " ex.PathDepth ex.LeafLength"
                    " ex.HasNewModel ex.NewModelLength"
                    " ex.Checksum ex.Extracted"
                    " ex.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz790 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented sldvrun returns numeric status and
        # sldvmakeharness a harness file path; analytic
        # core returns structs
        e = env("st=sldvrun('demo790'); s=st;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_real_analysis(self):
        # documented sldvrun runs formal analysis
        # (test generation / proving / error detection);
        # Analyzed is 0
        e = env("o=sldvoptions(); h=sldvrun('demo790',o,1);"
                " s=h.Analyzed;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_compat_check(self):
        # documented sldvcompat checks the real model
        # for unsupported blocks; Checked/Compatible 0
        e = env("h=sldvcompat('demo790'); s=h.Checked;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_harness_build_merge(self):
        # documented sldvmakeharness/sldvmergeharness
        # create and merge real harness models;
        # Created/Merged are 0
        e = env("h=sldvmakeharness('demo790');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_signal_logging(self):
        # documented sldvlogsignals simulates and logs
        # input port values; Logged/NumSignals are 0
        e = env("h=sldvlogsignals('demo790/ctrl790');"
                " s=h.Logged;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_options_object(self):
        # documented Sldv.Options properties are settable
        # (Mode, MaxProcessTime); analytic struct fixes
        # documented defaults
        e = env("o=sldvoptions();"
                " o.Mode='PropertyProving';"
                " s=o.ModeCode;")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_d7_runtest_extract(self):
        # documented sldvruntest simulates test cases
        # recording coverage and sldvextract builds a
        # new model; Ran/Extracted are 0
        e = env("d=sldvlogsignals('demo790/ctrl790');"
                " h=sldvruntest('demo790',d); s=h.Ran;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_dotted_api_absent(self):
        # documented sldv.test / sldv.condition /
        # Sldv.Options remain absent
        e = env("s=sldv.test(1);")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
