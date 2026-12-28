#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 798 Simulink Real-Time (Lane 2).

Candidates checked: Simulink 3D Animation closed at
step 758 and Automated Driving Toolbox at step 562,
Simulink Code Inspector has a dotted API (slci.*), and
Vehicle Dynamics Blockset / Powertrain Blockset have
too few plain documented names and are mostly blocks;
Simulink Real-Time had zero mentions in PHASES-fa.md
and DOCS-fa.md and was never built (only rejected in
earlier steps for fewer than twenty names).  13
documented absent plain names counted from official
MathWorks pages, this step builds the eight core names
slrealtime, slrtExplorer, slrtTETMonitor,
slrtAppGenerator, slrtApplicationInspector,
configureModelForTargetPlatform, getSTFName,
setipaddr.  Absence of all thirteen verified against
mr.BUILTINS before building (total 6393 at the check,
moving with parallel lanes; this file adds exactly 8).
Five more documented plain names remain absent and
unbuilt: slrtLogViewer, slrtPerformanceAnalyzer,
addTarget, removeTarget, getDefaultTargetName.
Contracts from official MathWorks pages: slrealtime
with no argument makes the Target object for the
default target computer TargetPC1 and with a name for
the named computer; slrtExplorer / slrtTETMonitor /
slrtAppGenerator take no argument and open the
Explorer / task-execution-time monitor / App
Generator; slrtApplicationInspector(path) opens the
property inspector for an .mldatx application file;
configureModelForTargetPlatform(target,model)
configures a model for the target platform;
getSTFName(target) returns the system target file
name; setipaddr(target) sets the IP address and
netmask.  No dotted name (slrealtime.* / slci.*)
faked.  No real engine: no target connected, no
application loaded or run, no window opened, no model
configured, no address set; Connected/Loaded/Running/
Opened/Generated/Configured/Known/Applied/
NumSignals/NumParameters/NumTasks/MaxTet/STFLength
are always 0 and no success is faked.  An in-memory
analytic core (name/path/leaf parsing, Simulated 1).
Seeded fuzz (three seeds) compares against the
independent closed-form reference below.  Deviations
D1-D8 in fuzz798-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("slrealtime slrtExplorer slrtTETMonitor "
         "slrtAppGenerator slrtApplicationInspector "
         "configureModelForTargetPlatform getSTFName "
         "setipaddr").split()
REJECTED = ("Slrealtime slRealTime slrealtimes "
            "slrtExplorers slrtexplorer "
            "slrtTETMonitors slrtAppGenerators "
            "slrtApplicationInspectors "
            "configureModelForTargetPlatforms "
            "getSTFNames setipaddrs slrtExplor").split()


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


class TestFuzz798(unittest.TestCase):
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
            "tg0=slrealtime();"
            " tg=slrealtime('TargetPC798');"
            " ex=slrtExplorer(); tet=slrtTETMonitor();"
            " gen=slrtAppGenerator();"
            " ins=slrtApplicationInspector("
            "'dir798/app798.mldatx');"
            " cfg=configureModelForTargetPlatform(tg,"
            "'model798');"
            " stf=getSTFName(tg); ip=setipaddr(tg);"
            " s=[tg0.NumArgs tg0.HasName tg0.NameLength"
            " tg0.Checksum tg0.Connected tg0.Loaded"
            " tg0.Running"
            " tg.NumArgs tg.HasName tg.NameLength"
            " tg.Checksum"
            " ex.NumArgs ex.NameLength ex.Checksum"
            " ex.Opened"
            " tet.NumArgs tet.NameLength tet.Checksum"
            " tet.Opened tet.NumTasks tet.MaxTet"
            " gen.NumArgs gen.NameLength gen.Checksum"
            " gen.Opened gen.Generated gen.NumApps"
            " ins.NumArgs ins.PathLength ins.PathDepth"
            " ins.LeafLength ins.BaseLength"
            " ins.ExtLength ins.IsMldatx ins.Checksum"
            " ins.Opened ins.NumSignals"
            " ins.NumParameters"
            " cfg.NumArgs cfg.TargetLength"
            " cfg.ModelLength cfg.Checksum"
            " cfg.Configured"
            " stf.NumArgs stf.TargetLength"
            " stf.STFLength stf.Known stf.Checksum"
            " ip.NumArgs ip.TargetLength ip.Checksum"
            " ip.Applied];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 9, 811, 0, 0, 0,
             1, 1, 11, 930,
             0, 12, 1302, 0,
             0, 14, 1434, 0, 0, 0,
             0, 16, 1677, 0, 0, 0,
             1, 20, 1, 13, 6, 6, 1, 1719, 0, 0, 0,
             2, 11, 8, 930 + 697, 0,
             1, 11, 0, 0, 930,
             1, 11, 930, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=slrealtime('a798','b798');"
                " s=h.Connected;",
                "h=slrealtime(42); s=h.Connected;",
                "h=slrtExplorer('x798'); s=h.Opened;",
                "h=slrtTETMonitor('x798'); s=h.Opened;",
                "h=slrtAppGenerator('x798');"
                " s=h.Generated;",
                "h=slrtApplicationInspector();"
                " s=h.Opened;",
                "h=slrtApplicationInspector(42);"
                " s=h.Opened;",
                "h=configureModelForTargetPlatform("
                "'TargetPC798'); s=h.Configured;",
                "h=configureModelForTargetPlatform("
                "'TargetPC798',42); s=h.Configured;",
                "h=configureModelForTargetPlatform("
                "42,'model798'); s=h.Configured;",
                "h=getSTFName(); s=h.Known;",
                "h=getSTFName(42); s=h.Known;",
                "h=setipaddr(); s=h.Applied;",
                "h=setipaddr(42); s=h.Applied;",
                "h=setipaddr('a798','b798');"
                " s=h.Applied;"):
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

        for seed in (798, 1798, 2798):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                named = rng.random() < 0.5
                target = "Target" + word if named \
                    else "TargetPC1"
                model = "m" + word
                prefix = rng.choice(
                    ["", "dir798/", "a/b798/"])
                ext = rng.choice(
                    ["mldatx", "mldatx", "slx", ""])
                app = prefix + "app" + word + (
                    "." + ext if ext else "")
                leaf, base, aext, depth = parts(app)
                # independent closed-form reference
                want = [
                    # slrealtime([name])
                    bool(named), bool(named),
                    len(target), csum(target), 0, 0, 0, 1,
                    # slrtExplorer()
                    0, 12, csum("slrtExplorer"), 0, 1,
                    # slrtTETMonitor()
                    0, 14, csum("slrtTETMonitor"),
                    0, 0, 0, 1,
                    # slrtAppGenerator()
                    0, 16, csum("slrtAppGenerator"),
                    0, 0, 0, 1,
                    # slrtApplicationInspector(path)
                    1, len(app), depth, len(leaf),
                    len(base), len(aext),
                    aext == "mldatx", csum(app),
                    0, 0, 0, 1,
                    # configureModelForTargetPlatform
                    2, len(target), len(model),
                    csum(target + model), 0, 1,
                    # getSTFName(target)
                    1, len(target), 0, 0, csum(target), 1,
                    # setipaddr(target)
                    1, len(target), csum(target), 0, 1,
                ]
                tg_src = f"'{target}'" if named else ""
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
                    " s=[tg.NumArgs tg.HasName"
                    " tg.NameLength tg.Checksum"
                    " tg.Connected tg.Loaded tg.Running"
                    " tg.Simulated"
                    " ex.NumArgs ex.NameLength"
                    " ex.Checksum ex.Opened ex.Simulated"
                    " tet.NumArgs tet.NameLength"
                    " tet.Checksum tet.Opened"
                    " tet.NumTasks tet.MaxTet"
                    " tet.Simulated"
                    " gen.NumArgs gen.NameLength"
                    " gen.Checksum gen.Opened"
                    " gen.Generated gen.NumApps"
                    " gen.Simulated"
                    " ins.NumArgs ins.PathLength"
                    " ins.PathDepth ins.LeafLength"
                    " ins.BaseLength ins.ExtLength"
                    " ins.IsMldatx ins.Checksum"
                    " ins.Opened ins.NumSignals"
                    " ins.NumParameters ins.Simulated"
                    " cfg.NumArgs cfg.TargetLength"
                    " cfg.ModelLength cfg.Checksum"
                    " cfg.Configured cfg.Simulated"
                    " stf.NumArgs stf.TargetLength"
                    " stf.STFLength stf.Known"
                    " stf.Checksum stf.Simulated"
                    " ip.NumArgs ip.TargetLength"
                    " ip.Checksum ip.Applied"
                    " ip.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz798 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented slrealtime returns a Target object
        # and getSTFName returns STF name text; analytic
        # core returns structs
        e = env("tg=slrealtime(); s=getSTFName(tg);")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_real_connection(self):
        # documented Target connects to a real target
        # computer; Connected is 0
        e = env("tg=slrealtime(); s=tg.Connected;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_explorer_window(self):
        # documented slrtExplorer opens the real
        # Explorer; Opened is 0
        e = env("h=slrtExplorer(); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_tet_monitoring(self):
        # documented slrtTETMonitor shows real task
        # execution times; NumTasks/MaxTet are 0
        e = env("h=slrtTETMonitor(); s=h.NumTasks;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_app_generation(self):
        # documented slrtAppGenerator generates a real
        # instrument panel app; Generated is 0
        e = env("h=slrtAppGenerator(); s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_application_inspection(self):
        # documented inspector reads the .mldatx file
        # and lists signals/parameters; counts are 0
        e = env("h=slrtApplicationInspector("
                "'app798.mldatx'); s=h.NumSignals;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d7_configure_and_stf(self):
        # documented configure applies platform settings
        # and getSTFName returns a real STF name;
        # Configured/Known/STFLength are 0
        e = env("tg=slrealtime();"
                " h=configureModelForTargetPlatform(tg,"
                "'model798'); s=h.Configured;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_and_setipaddr(self):
        # documented slrtLogViewer etc. remain unbuilt
        # and setipaddr never applies an address;
        # Applied is 0
        e = env("tg=slrealtime(); h=setipaddr(tg);"
                " s=h.Applied;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
