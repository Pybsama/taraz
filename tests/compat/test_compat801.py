#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 801 Simulink Real-Time compat
(Lane 1).

D1-D8 from fuzz798-fa.md, half-closed honestly in
ext_compat801.py: 5 new documented MathWorks plain
names (the five unbuilt documented names catalogued in
step 798, re-verified in the official MathWorks
Simulink Real-Time function list; absence verified
against mr.BUILTINS at total 6403 before building,
moving with parallel lanes; this file adds exactly 5)
slrtLogViewer, slrtPerformanceAnalyzer, addTarget,
removeTarget, getDefaultTargetName, plus 8 overrides
of the step-798 names.  The step-798 fuzz basket is
preserved exactly (rerun: 270 cases, 15120 elements,
0 mismatches) and only real measurable behaviour and
honest fields were added.  No success is faked:
Connected/Loaded/Running/Opened/Generated/Configured/
Known/Applied/NumSignals/NumParameters/NumTasks/
MaxTet/STFLength/NumApps/NumLogEntries/NumThreads/
Added/Removed/Stored/NumTargets/AddressKnown are
always 0, no target is connected, loaded or run, no
window or tab or analyzer is opened, no application
or trace file is read, no model is configured, no
address is set and no target definition is added,
removed or stored.
D1 half: Message plus documented texts and real
on-disk existence; factory default name as real text
(FactoryDefaultName TargetPC1); single outputs stay
structs (pinned).  D2 half: real IsDefaultName;
nothing connected, loaded or run (pinned).  D3 half:
real window/tab title texts; no Explorer or log tab
opened (pinned).  D4 half: real tab name, real trace
file existence and documented extension (IsTraceFile
txt/log); no task times shown (pinned).  D5 half:
real generator title text; no app generated (pinned).
D6 half: real .mldatx file existence; nothing read
or listed (pinned).  D7 half: real model-file
existence, documented STF name as real text
(DocumentedSTFName slrealtime.tlc, no platform
claimed known); nothing configured (pinned).  D8
half: the five plain documented names built,
setipaddr Message/AddressKnown/IsDefaultName; no
definition added, removed or stored and no address
applied (pinned); setDefaultTargetName/getTargetNames/
getTargetSettings stay unbuilt.  Labelled guesses are
in the ext_compat801.py docstring.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("slrtLogViewer slrtPerformanceAnalyzer "
       "addTarget removeTarget "
       "getDefaultTargetName").split()
OVERRIDES = ("slrealtime slrtExplorer slrtTETMonitor "
             "slrtAppGenerator "
             "slrtApplicationInspector "
             "configureModelForTargetPlatform "
             "getSTFName setipaddr").split()
REJECTED = ("addTargets removeTargets "
            "getDefaultTargetNames slrtLogViewers "
            "slrtPerformanceAnalyzers AddTarget "
            "RemoveTarget GetDefaultTargetName "
            "slrtlogviewer slrtperformanceanalyzer "
            "addtarget removetarget "
            "getdefaulttargetname "
            "setDefaultTargetName getTargetNames "
            "getTargetSettings").split()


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


class TestCompat801(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 5)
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

    def test_d1_message_and_texts(self):
        e = env(
            "tg=slrealtime();"
            " stf=getSTFName(tg);"
            " d=getDefaultTargetName(tg);"
            " ins=slrtApplicationInspector('mr.py');"
            " s=[length(tg.Message)>0"
            " length(tg.DefaultName) tg.IsDefaultName"
            " length(stf.DocumentedSTFName)"
            " stf.STFLength stf.Known"
            " length(d.FactoryDefaultName) d.Stored"
            " d.NumTargets ins.FileExists ins.IsMldatx"
            " length(ins.Message)>0];")
        np.testing.assert_allclose(
            val(e),
            [1, len("TargetPC1"), 1,
             len("slrealtime.tlc"), 0, 0,
             len("TargetPC1"), 0, 0, 1, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d2_connection_fields(self):
        e = env(
            "tg0=slrealtime();"
            " tg=slrealtime('TargetPC801');"
            " s=[tg0.Connected tg0.Loaded tg0.Running"
            " tg0.IsDefaultName tg.Connected"
            " tg.IsDefaultName tg.NameLength"
            " length(tg.Message)>0];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 1, 0, 0, 11, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_explorer_and_log_viewer(self):
        e = env(
            "ex=slrtExplorer(); log=slrtLogViewer();"
            " s=[ex.Opened length(ex.WindowTitle)"
            " log.Opened log.NumLogEntries"
            " length(log.TabName) log.NameLength"
            " log.Checksum];")
        np.testing.assert_allclose(
            val(e),
            [0, len("Simulink Real-Time Explorer"),
             0, 0, len("System Log Viewer"),
             len("slrtLogViewer"),
             csum("slrtLogViewer")],
            rtol=1e-12, atol=1e-12)

    def test_d4_tet_and_performance_analyzer(self):
        e = env(
            "tet=slrtTETMonitor();"
            " p0=slrtPerformanceAnalyzer();"
            " p1=slrtPerformanceAnalyzer("
            "'dir801/trace801.log');"
            " p2=slrtPerformanceAnalyzer('mr.py');"
            " s=[tet.Opened tet.NumTasks tet.MaxTet"
            " length(tet.TabName)"
            " p0.NumArgs p0.HasFile p0.Opened"
            " p0.Loaded p0.NumThreads p0.FileExists"
            " p1.NumArgs p1.HasFile p1.IsTraceFile"
            " p1.FileExists p1.PathDepth p1.Loaded"
            " p2.FileExists p2.IsTraceFile];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 0, len("TET Monitor"),
             0, 0, 0, 0, 0, 0,
             1, 1, 1, 0, 1, 0, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d5_app_generator_fields(self):
        e = env(
            "gen=slrtAppGenerator();"
            " s=[gen.Opened gen.Generated gen.NumApps"
            " length(gen.GeneratorTitle)"
            " length(gen.Message)>0];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 0, len("App Generator"), 1],
            rtol=1e-12, atol=1e-12)

    def test_d6_inspector_file_existence(self):
        e = env(
            "i1=slrtApplicationInspector("
            "'app801none.mldatx');"
            " i2=slrtApplicationInspector('mr.py');"
            " s=[i1.Opened i1.NumSignals"
            " i1.NumParameters i1.IsMldatx"
            " i1.FileExists i2.FileExists i2.IsMldatx"
            " length(i1.Message)>0];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 1, 0, 1, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d7_configure_and_stf_fields(self):
        e = env(
            "tg=slrealtime('TargetPC801');"
            " cfg=configureModelForTargetPlatform(tg,"
            "'model801none');"
            " stf=getSTFName(tg);"
            " s=[cfg.Configured cfg.ModelFileExists"
            " cfg.IsDefaultName cfg.ModelLength"
            " stf.Known stf.STFLength"
            " length(stf.DocumentedSTFName)"
            " stf.IsDefaultName"
            " length(cfg.Message)>0];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 0, len("model801none"), 0, 0,
             len("slrealtime.tlc"), 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d8_plain_names_work(self):
        # the five documented plain names run; nothing
        # is added, removed, stored or applied, and
        # add-then-read keeps no registry
        e = env(
            "tg=slrealtime();"
            " ad=addTarget(tg,'TargetPC801');"
            " rm=removeTarget(tg,'TargetPC801');"
            " d=getDefaultTargetName(tg);"
            " ip=setipaddr(tg);"
            " s=[ad.Added ad.Stored ad.NumTargets"
            " ad.TargetNameLength ad.IsDefaultName"
            " rm.Removed rm.Stored rm.NumTargets"
            " length(d.FactoryDefaultName) d.Stored"
            " ip.Applied ip.AddressKnown"
            " ip.IsDefaultName];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 0, len("TargetPC801"), 0,
             0, 0, 0, len("TargetPC1"), 0, 0, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=slrtLogViewer('x801'); s=h.Opened;",
                "h=slrtPerformanceAnalyzer(42);"
                " s=h.Opened;",
                "h=slrtPerformanceAnalyzer('a801',"
                "'b801'); s=h.Opened;",
                "h=addTarget('Targets801'); s=h.Added;",
                "h=addTarget('Targets801',42);"
                " s=h.Added;",
                "h=addTarget(42,'TargetPC801');"
                " s=h.Added;",
                "h=removeTarget('Targets801');"
                " s=h.Removed;",
                "h=removeTarget('Targets801',42);"
                " s=h.Removed;",
                "h=getDefaultTargetName(42); s=h.Stored;",
                "h=getDefaultTargetName('a801','b801');"
                " s=h.Stored;",
                "h=slrealtime('a801','b801');"
                " s=h.Connected;",
                "h=setipaddr(42); s=h.Applied;"):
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

        for seed in (801, 1801, 2801):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                named = rng.random() < 0.5
                target = "Target" + word if named \
                    else "TargetPC1"
                model = "m" + word + "801none"
                prefix = rng.choice(
                    ["", "dir801/", "a/b801/"])
                ext = rng.choice(
                    ["mldatx", "mldatx", "slx", ""])
                app = prefix + "app" + word + "801none" \
                    + ("." + ext if ext else "")
                aleaf, abase, aext, adepth = parts(app)
                has_trace = rng.random() < 0.5
                text_ext = rng.choice(
                    ["txt", "log", "py", ""])
                trace = prefix + "trace" + word \
                    + "801none" + (
                        "." + text_ext if text_ext
                        else "") if has_trace else ""
                tleaf, tbase, text_actual, tdepth = \
                    parts(trace)
                new_target = rng.choice(
                    ["TargetPC1", "New" + word])
                has_targets = rng.random() < 0.5
                def_targets = target if has_targets \
                    else ""
                is_def = target == "TargetPC1"
                # independent closed-form reference
                want = [
                    # slrealtime override
                    bool(named), bool(named),
                    len(target), csum(target),
                    0, 0, 0, is_def, len("TargetPC1"), 1,
                    # slrtExplorer override
                    0, 12, csum("slrtExplorer"),
                    len("Simulink Real-Time Explorer"), 1,
                    # slrtTETMonitor override
                    0, 0, 0, len("TET Monitor"),
                    csum("slrtTETMonitor"),
                    # slrtAppGenerator override
                    0, 0, 0, len("App Generator"),
                    csum("slrtAppGenerator"),
                    # slrtApplicationInspector override
                    len(app), adepth, len(aleaf),
                    aext == "mldatx", 0, 0, 0, csum(app),
                    # configureModelForTargetPlatform
                    0, 0, is_def, len(target), len(model),
                    csum(target + model),
                    # getSTFName override
                    0, 0, len("slrealtime.tlc"), is_def,
                    csum(target),
                    # setipaddr override
                    0, 0, is_def, len(target),
                    csum(target),
                    # slrtLogViewer (new)
                    0, 0, len("System Log Viewer"),
                    len("slrtLogViewer"),
                    csum("slrtLogViewer"),
                    # slrtPerformanceAnalyzer (new)
                    bool(has_trace), bool(has_trace),
                    len(trace), tdepth, len(tleaf),
                    text_actual in ("txt", "log"),
                    0, 0, 0, 0,
                    csum(trace or
                         "slrtPerformanceAnalyzer"),
                    # addTarget (new)
                    0, 0, 0, len(target),
                    len(new_target),
                    new_target == "TargetPC1",
                    csum(target + new_target),
                    # removeTarget (new)
                    0, 0, 0, len(new_target),
                    csum(target + new_target),
                    # getDefaultTargetName (new)
                    bool(has_targets), len(def_targets),
                    len("TargetPC1"), 0, 0,
                    csum(def_targets or "TargetPC1"),
                ]
                tg_src = f"'{target}'" if named else ""
                perf_src = f"'{trace}'" if has_trace \
                    else ""
                def_src = "tg" if has_targets else ""
                src_code = (
                    f"tg=slrealtime({tg_src});"
                    " ex=slrtExplorer();"
                    " tet=slrtTETMonitor();"
                    " gen=slrtAppGenerator();"
                    f" ins=slrtApplicationInspector("
                    f"'{app}');"
                    " cfg=configureModelForTargetPlatform"
                    f"(tg,'{model}');"
                    " stf=getSTFName(tg);"
                    " ip=setipaddr(tg);"
                    " log=slrtLogViewer();"
                    f" perf=slrtPerformanceAnalyzer("
                    f"{perf_src});"
                    f" ad=addTarget(tg,'{new_target}');"
                    f" rm=removeTarget(tg,"
                    f"'{new_target}');"
                    f" d=getDefaultTargetName({def_src});"
                    " s=[tg.NumArgs tg.HasName"
                    " tg.NameLength tg.Checksum"
                    " tg.Connected tg.Loaded tg.Running"
                    " tg.IsDefaultName"
                    " length(tg.DefaultName)"
                    " length(tg.Message)>0"
                    " ex.Opened ex.NameLength ex.Checksum"
                    " length(ex.WindowTitle)"
                    " length(ex.Message)>0"
                    " tet.Opened tet.NumTasks tet.MaxTet"
                    " length(tet.TabName) tet.Checksum"
                    " gen.Opened gen.Generated gen.NumApps"
                    " length(gen.GeneratorTitle)"
                    " gen.Checksum"
                    " ins.PathLength ins.PathDepth"
                    " ins.LeafLength ins.IsMldatx"
                    " ins.FileExists ins.NumSignals"
                    " ins.NumParameters ins.Checksum"
                    " cfg.Configured cfg.ModelFileExists"
                    " cfg.IsDefaultName cfg.TargetLength"
                    " cfg.ModelLength cfg.Checksum"
                    " stf.STFLength stf.Known"
                    " length(stf.DocumentedSTFName)"
                    " stf.IsDefaultName stf.Checksum"
                    " ip.Applied ip.AddressKnown"
                    " ip.IsDefaultName ip.TargetLength"
                    " ip.Checksum"
                    " log.Opened log.NumLogEntries"
                    " length(log.TabName) log.NameLength"
                    " log.Checksum"
                    " perf.NumArgs perf.HasFile"
                    " perf.PathLength perf.PathDepth"
                    " perf.LeafLength perf.IsTraceFile"
                    " perf.FileExists perf.Opened"
                    " perf.Loaded perf.NumThreads"
                    " perf.Checksum"
                    " ad.Added ad.Stored ad.NumTargets"
                    " ad.TargetsLength"
                    " ad.TargetNameLength"
                    " ad.IsDefaultName ad.Checksum"
                    " rm.Removed rm.Stored rm.NumTargets"
                    " rm.TargetNameLength rm.Checksum"
                    " d.NumArgs d.TargetsLength"
                    " length(d.FactoryDefaultName)"
                    " d.Stored d.NumTargets"
                    " d.Checksum];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz801 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 150)
        self.assertGreaterEqual(elements, 5000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_d1_return_shape(self):
        e = env("tg=slrealtime(); s=getSTFName(tg);")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d2_real_connection(self):
        e = env("tg=slrealtime(); s=tg.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_explorer_window(self):
        e = env("h=slrtExplorer(); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d4_tet_monitoring(self):
        e = env("h=slrtTETMonitor(); s=h.NumTasks;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d5_app_generation(self):
        e = env("h=slrtAppGenerator(); s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d6_application_inspection(self):
        e = env("h=slrtApplicationInspector("
                "'app801.mldatx'); s=h.NumSignals;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_d7_configure_and_stf(self):
        e = env("tg=slrealtime();"
                " h=configureModelForTargetPlatform(tg,"
                "'model801'); s=h.Configured;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d8_target_registry(self):
        e = env("tg=slrealtime();"
                " h=addTarget(tg,'TargetPC801');"
                " s=h.Added;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
