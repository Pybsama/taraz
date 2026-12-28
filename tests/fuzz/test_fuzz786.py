#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 786 Polyspace core (Lane 2).

The family had zero mentions in PHASES-fa.md and was
never fuzzed.  The first candidate was sufficient, so
Embedded Coder / MATLAB Coder / Datafeed Toolbox /
Spreadsheet Link were not evaluated: 14 documented
absent plain names were counted and this step builds
the eight core names polyspaceBugFinder,
polyspaceCodeProver, polyspaceConfigure, polyspaceroot,
polyspacesetup, pslinkoptions, pslinkrun,
polyspacePackNGo.  Absence of all eight verified
against mr.BUILTINS before building (total 6349 at the
check, moving with parallel lanes; this file adds
exactly 8).  Six more documented plain names remain
absent and unbuilt: polyspaceBugFinderServer,
polyspaceCodeProverServer, polyspaceAutosar, pslinkfun,
polyspaceArtifact, pslinkrunCrossRelease.  Contracts
from official MathWorks pages: polyspaceBugFinder /
polyspaceCodeProver open the UI with no argument and
run analysis on a project file (.psprj/.psprjx), a
results file, -sources, -results-dir or -options-file,
returning status; polyspaceConfigure traces a build
command and creates a project or options file (-prog,
-output-options-file, -output-platform-project,
-compilation-database, -no-project, -no-build);
polyspaceroot returns the installation folder;
polyspacesetup install/uninstall/showpolyspacefolders
with polyspaceFolder and silent options links or
unlinks the installation; pslinkoptions('ec' /
'codegen' / model / S-Function) builds an options
object with documented defaults ResultDir
results_$ModelName$, VerificationSettings PrjConfig,
VerificationMode BugFinder; pslinkrun analyzes a
model, -slcc target or -codegenfolder and returns
results folders; polyspacePackNGo packages analysis
options for generated code and returns the archive
path.  Dotted candidates honestly rejected and
catalogued in D8, none faked: polyspace.Project,
polyspace.Options, polyspace.BugFinderResults,
polyspace.CodeProverResults,
polyspace.CodingRulesOptions,
polyspace.GenericTargetOptions,
polyspace.ModelLinkOptions and any related matlab.*.
No real engine: no analysis runs, no project or
options file is created, no installation is found or
linked, no archive is packaged;
Status/Analyzed/Created/Found/Integrated/Packaged are
always 0 and no success is faked.  An in-memory
analytic core (target/extension/mode/flag/option
parsing, Simulated 1).  Seeded fuzz (three seeds)
compares against the independent closed-form reference
below.  Deviations D1-D8 in fuzz786-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("polyspaceBugFinder polyspaceCodeProver "
         "polyspaceConfigure polyspaceroot "
         "polyspacesetup pslinkoptions pslinkrun "
         "polyspacePackNGo").split()
REJECTED = ("PolyspaceBugFinder polyspacebugfinder "
            "polyspacecodeprover PolyspaceCodeProver "
            "polyspaceconfigure polyspaceRoot "
            "polyspaceSetup psLinkOptions psLinkRun "
            "polyspacePackngo polyspacepackNGo "
            "polyspacesetups").split()

EXT_CODE = {"psprj": 1, "psprjx": 2, "c": 3, "cpp": 4,
            "cxx": 5, "h": 6, "zip": 7}


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    depth = path.count("/") + path.count("\\")
    leaf = path.replace("\\", "/").rsplit("/", 1)[-1]
    if "." in leaf[1:]:
        base, ext = leaf.rsplit(".", 1)
    else:
        base, ext = leaf, ""
    return base, ext.lower(), depth


def csum(s):
    return sum(ord(c) for c in s)


class TestFuzz786(unittest.TestCase):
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
            "b0=polyspaceBugFinder();"
            " b1=polyspaceBugFinder('demo786.psprjx',"
            "'-nodesktop');"
            " c1=polyspaceCodeProver('-sources',"
            "'demo786.c','-results-dir','res786');"
            " cf=polyspaceConfigure('-prog','demo786',"
            "'make','-B');"
            " cf2=polyspaceConfigure("
            "'-output-options-file','opts786',"
            "'gcc','demo786.c');"
            " rt=polyspaceroot();"
            " su=polyspacesetup('install',"
            "'polyspaceFolder','dir786','silent',1);"
            " su2=polyspacesetup('uninstall');"
            " o1=pslinkoptions('ec');"
            " o2=pslinkoptions('codegen');"
            " o3=pslinkoptions('demo786');"
            " r1=pslinkrun('demo786',o1,1);"
            " r2=pslinkrun('-codegenfolder',"
            "'codegen/lib/demo786',o2);"
            " r3=pslinkrun();"
            " pk=polyspacePackNGo('demo786',[],1);"
            " s=[b0.ModeCode b0.Status b1.ModeCode"
            " b1.ExtCode b1.NoDesktop b1.ProductCode"
            " c1.ModeCode c1.HasSources"
            " c1.HasResultsDir c1.NumOptions"
            " c1.ProductCode cf.NumOptions cf.HasProg"
            " cf.OutputCode cf.BuildTokens cf.Created"
            " cf2.OutputCode cf2.BuildTokens"
            " rt.RootLength rt.Found su.ActionCode"
            " su.HasFolder su.Silent su.Integrated"
            " su2.ActionCode o1.KindCode o2.KindCode"
            " o3.KindCode o1.VerificationModeCode"
            " o1.ResultDirLength"
            " o1.VerificationSettingsLength"
            " r1.ModeCode r1.HasOpts r1.AsModelRef"
            " r1.Analyzed r2.ModeCode r2.HasOpts"
            " r2.PathDepth r3.ModeCode pk.ModelLength"
            " pk.HasOpts pk.AsModelRef pk.Packaged];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 1, 2, 1, 1, 3, 1, 1, 2, 2, 1, 1, 0,
             2, 0, 1, 2, 0, 0, 1, 1, 1, 0, 2, 1, 2, 3,
             1, 19, 9, 1, 1, 1, 0, 3, 1, 2, 0, 7, 0,
             1, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=polyspaceBugFinder('-bogus','x786');"
                " s=h.Status;",
                "h=polyspaceBugFinder('-sources');"
                " s=h.Status;",
                "h=polyspaceCodeProver(42); s=h.Status;",
                "h=polyspaceConfigure(); s=h.Created;",
                "h=polyspaceConfigure('-bogus','make');"
                " s=h.Created;",
                "h=polyspaceConfigure('-prog');"
                " s=h.Created;",
                "h=polyspaceroot('x786'); s=h.Found;",
                "h=polyspacesetup('bogus');"
                " s=h.Integrated;",
                "h=polyspacesetup('install','silent',2);"
                " s=h.Integrated;",
                "h=pslinkoptions(); s=h.KindCode;",
                "h=pslinkrun('-bogus','demo786');"
                " s=h.Analyzed;",
                "h=pslinkrun('-codegenfolder');"
                " s=h.Analyzed;",
                "h=polyspacePackNGo(); s=h.Packaged;",
                "h=polyspacePackNGo('demo786',[],2);"
                " s=h.Packaged;"):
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

        for seed in (786, 1786, 2786):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                prefix = rng.choice(
                    ["", "dir786/", "a/b786/"])
                proj_ext = rng.choice(
                    ["psprj", "psprjx", "c"])
                proj = prefix + word + "." + proj_ext
                src = prefix + word + rng.choice(
                    [".c", ".cpp", ".cxx"])
                res = "res" + word
                nodesktop = rng.randint(0, 1)
                conf_kind = rng.randint(0, 1)
                prog = "p" + word
                action = rng.choice(
                    ["install", "uninstall",
                     "showpolyspacefolders"])
                folder = prefix + "ps" + word
                silent = rng.randint(0, 1)
                opt_target = rng.choice(
                    ["ec", "codegen", word])
                run_kind = rng.randint(0, 2)
                model = "m" + word
                cg_folder = "codegen/lib/" + word
                as_ref = rng.randint(0, 1)
                # independent closed-form reference
                pb, pe, pd = parts(proj)
                bf_mode = 1 if pe in ("psprj",
                                      "psprjx") else 2
                bf_nargs = 1 + nodesktop
                cp_nargs = 4 + nodesktop
                if conf_kind == 0:
                    conf_toks = ["-prog", prog,
                                 "make", "-B"]
                    conf_want = [4, 1, len(prog), 1, 0,
                                 0, 2, len("make") + 2,
                                 csum(" ".join(conf_toks)),
                                 0, 1]
                    conf_src = (f"'-prog','{prog}',"
                                "'make','-B'")
                else:
                    conf_toks = ["-output-options-file",
                                 prog, "gcc", src]
                    conf_want = [4, 1, 0, 0, 1, 0, 2,
                                 3 + len(src),
                                 csum(" ".join(conf_toks)),
                                 0, 1]
                    conf_src = (
                        "'-output-options-file',"
                        f"'{prog}','gcc','{src}'")
                act_code = {"install": 1,
                            "uninstall": 2,
                            "showpolyspacefolders": 3
                            }[action]
                if action == "install":
                    su_src = (f"'install',"
                              f"'polyspaceFolder',"
                              f"'{folder}','silent',"
                              f"{silent}")
                    su_want = [1, 5, len(folder), 1,
                               silent, csum(folder),
                               0, 1]
                else:
                    su_src = f"'{action}'"
                    su_want = [act_code, 1, 0, 0, 0, 0,
                               0, 1]
                kind = {"ec": 1, "codegen": 2}.get(
                    opt_target, 3)
                if run_kind == 0:
                    run_src = f"'{model}',o,{as_ref}"
                    run_target, run_mode = model, 1
                    run_nargs, run_opts = 3, 1
                    run_ref = as_ref
                elif run_kind == 1:
                    run_src = f"'-slcc','{model}',o"
                    run_target, run_mode = model, 2
                    run_nargs, run_opts = 3, 1
                    run_ref = 0
                else:
                    run_src = (f"'-codegenfolder',"
                               f"'{cg_folder}',o")
                    run_target, run_mode = cg_folder, 3
                    run_nargs, run_opts = 3, 1
                    run_ref = 0
                rb, re_, rd = parts(run_target)
                want = [
                    # polyspaceBugFinder(proj [, -nodesktop])
                    bf_nargs, len(proj), len(pb),
                    len(pe), EXT_CODE.get(pe, 0),
                    bf_mode, nodesktop, 0, 0,
                    nodesktop, pd, csum(proj), 1, 0, 0, 1,
                    # polyspaceCodeProver(-sources src
                    #   -results-dir res [, -nodesktop])
                    cp_nargs, 0, 0, 0, 0, 3,
                    2 + nodesktop, 1, 1, nodesktop, 0, 0,
                    2, 0, 0, 1,
                    # polyspaceConfigure(...)
                    *conf_want,
                    # polyspaceroot()
                    0, 0, 1,
                    # polyspacesetup(...)
                    *su_want,
                    # pslinkoptions(opt_target)
                    len(opt_target), kind, 1, 19, 9, 0,
                    csum(opt_target), 1,
                    # pslinkrun(...)
                    run_nargs, run_mode,
                    len(run_target), run_opts, run_ref,
                    rd, csum(run_target), 0, 0, 1,
                    # polyspacePackNGo(model, o, as_ref)
                    len(model), 3, 1, as_ref, 0,
                    csum(model), 0, 1,
                ]
                nd_src = ",'-nodesktop'" if nodesktop \
                    else ""
                src_code = (
                    f"b=polyspaceBugFinder('{proj}'"
                    f"{nd_src});"
                    f" c=polyspaceCodeProver('-sources',"
                    f"'{src}','-results-dir','{res}'"
                    f"{nd_src});"
                    f" cf=polyspaceConfigure({conf_src});"
                    " rt=polyspaceroot();"
                    f" su=polyspacesetup({su_src});"
                    f" o=pslinkoptions('{opt_target}');"
                    f" r=pslinkrun({run_src});"
                    f" pk=polyspacePackNGo('{model}',o,"
                    f"{as_ref});"
                    " s=[b.NumArgs b.TargetLength"
                    " b.BaseLength b.ExtLength b.ExtCode"
                    " b.ModeCode b.NumOptions b.HasSources"
                    " b.HasResultsDir b.NoDesktop"
                    " b.PathDepth b.Checksum"
                    " b.ProductCode b.Status b.Analyzed"
                    " b.Simulated"
                    " c.NumArgs c.TargetLength"
                    " c.BaseLength c.ExtLength c.ExtCode"
                    " c.ModeCode c.NumOptions c.HasSources"
                    " c.HasResultsDir c.NoDesktop"
                    " c.PathDepth c.Checksum"
                    " c.ProductCode c.Status c.Analyzed"
                    " c.Simulated"
                    " cf.NumArgs cf.NumOptions"
                    " cf.ProgLength cf.HasProg"
                    " cf.OutputCode"
                    " cf.HasCompilationDatabase"
                    " cf.BuildTokens cf.BuildLength"
                    " cf.Checksum cf.Created cf.Simulated"
                    " rt.RootLength rt.Found rt.Simulated"
                    " su.ActionCode su.NumArgs"
                    " su.FolderLength su.HasFolder"
                    " su.Silent su.Checksum su.Integrated"
                    " su.Simulated"
                    " o.TargetLength o.KindCode"
                    " o.VerificationModeCode"
                    " o.ResultDirLength"
                    " o.VerificationSettingsLength"
                    " o.OpenProjectManager o.Checksum"
                    " o.Simulated"
                    " r.NumArgs r.ModeCode r.TargetLength"
                    " r.HasOpts r.AsModelRef r.PathDepth"
                    " r.Checksum r.Status r.Analyzed"
                    " r.Simulated"
                    " pk.ModelLength pk.NumArgs pk.HasOpts"
                    " pk.AsModelRef pk.ZipLength"
                    " pk.Checksum pk.Packaged"
                    " pk.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz786 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented polyspaceBugFinder returns status,
        # polyspaceroot a folder path, pslinkrun results
        # folders; analytic core returns structs
        e = env("st=polyspaceBugFinder('demo786.psprjx');"
                " s=st;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_real_analysis(self):
        # documented Bug Finder / Code Prover run real
        # static analysis; Analyzed is 0
        e = env("h=polyspaceBugFinder('-sources',"
                "'demo786.c'); s=h.Analyzed;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_configure_build_trace(self):
        # documented polyspaceConfigure traces the build
        # and creates a project/options file; Created 0
        e = env("h=polyspaceConfigure('-prog','demo786',"
                "'make','-B'); s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_installation_root(self):
        # documented polyspaceroot returns the real
        # installation folder; Found is 0
        e = env("h=polyspaceroot(); s=h.Found;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_setup_link(self):
        # documented polyspacesetup links/unlinks the
        # installation; Integrated is 0
        e = env("h=polyspacesetup('install');"
                " s=h.Integrated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_options_object(self):
        # documented pslinkoptions object properties are
        # settable (VerificationMode, ResultDir); the
        # analytic struct fixes documented defaults
        e = env("o=pslinkoptions('ec');"
                " o.VerificationMode='CodeProver';"
                " s=o.VerificationModeCode;")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_d7_link_run_pack(self):
        # documented pslinkrun analyzes generated code
        # and polyspacePackNGo writes an archive;
        # Analyzed/Packaged are 0
        e = env("h=pslinkrun('demo786'); s=h.Analyzed;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_dotted_api_absent(self):
        # documented polyspace.Project / polyspace.Options
        # / polyspace.BugFinderResults remain absent
        e = env("s=polyspace.Project();")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
