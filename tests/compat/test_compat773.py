#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 773 Preferences/Environment
compatibility (Lane 1).

Addresses D1-D8 of fuzz770-fa.md in ext_compat773.py:
5 documented new names (doc, lookfor, helpwin,
commandhistory, isstudent; absence verified against
mr.BUILTINS before building, total 6246 at the check)
and 32 overrides (every step-770 name).  The step-770
fuzz basket is preserved exactly (270 cases, 16470
elements, 0 mismatches on re-run); only honest fields
and measurable real behaviour were added: preferences()
reports real on-disk existence of the simulated roots
and the real preference file, computer/platform flags
derive from sys.platform/platform.machine/sys.byteorder,
ver carries the real Taraz version, memory carries the
real physical bytes beside the simulated constants,
preferences persist in a real JSON file under the system
temp folder and reload at registration, the five
preference names unify this registry with the
ext_compat769 registry behind uigetpref and restore
documented getpref()/getpref(group), genpath really
scans an existing folder (excluding private/@/+ and
excludeDirs) and savepath(file) really writes the path,
opengl save persists its mode, and doc/lookfor/helpwin
really search the registered help while commandhistory
counts the real history file.  1 pin removed from
test_fuzz770 (D8 doc now exists), 7 remain there; the
remainders (real folders, real window, MATLAB version
number and Windows-only memory error, matlab.prf under
prefdir, interpreter search path, real bench timing and
GPU, no-output forms with terminal/sound effects, dotted
matlab.*) are pinned expectedFailure below, never
claimed closed.
"""
import json
import os
import random
import tempfile
import unittest

import numpy as np

import mr

NEW = "doc lookfor helpwin commandhistory isstudent".split()
OVERRIDES = (
    "prefdir getpref setpref addpref rmpref ispref "
    "preferences matlabroot userpath computer ispc ismac "
    "isunix islinux ver license inmem memory "
    "maxNumCompThreads restoredefaultpath rehash "
    "matlabrc path2rc savepath genpath bench whatsnew "
    "opengl rendererinfo more beep commandwindow").split()
REJECTED = ("isStudent commandHistory helpWin lookFor "
            "Doc isSTUDENT").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestCompat773(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 5)
        self.assertEqual(len(OVERRIDES), 32)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 6)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_honest_root_existence(self):
        e = env(
            "addpref('d1g773','v',1); p=preferences();"
            " s=[p.PrefDirLength p.PrefDirExists"
            " p.MatlabRootExists p.PrefFileExists"
            " exist(p.PrefFile,'file')"
            " strcmp(p.PrefDir,prefdir())"
            " strcmp(p.MatlabRoot,matlabroot())];")
        np.testing.assert_allclose(
            val(e), [25, 0, 0, 1, 2, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d2_honest_window_fields(self):
        e = env(
            "p=preferences(); w=whatsnew('matlab');"
            " c=commandwindow();"
            " s=[p.DialogOpen p.WindowOpen p.Simulated"
            " w.Open w.WindowOpen w.TopicLength"
            " c.Focused c.WindowOpen c.Simulated];")
        np.testing.assert_allclose(
            val(e), [0, 0, 1, 0, 0, 6, 1, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_real_platform_and_memory(self):
        e = env(
            "[c,mx,en]=computer(); v=ver('matlab');"
            " mem=memory();"
            " s=[strcmp(c,'GLNXA64')"
            " strcmp(computer('arch'),'glnxa64')"
            " strcmp(en,'L') ispc() ismac() isunix()"
            " islinux() v.Simulated v.NumNames"
            " length(v.TarazVersion)>0"
            " strcmp(v.Platform,'glnxa64')"
            " mem.WindowsOnly"
            " mem.RealPhysicalMemoryBytes>0"
            " strcmp(mem.Platform,'glnxa64')"
            " mem.MemUsedMATLAB/2^28];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 0, 0, 1, 1, 1, 32, 1, 1,
                     1, 1, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d4_prefs_persist_and_unify(self):
        e = env(
            "addpref('d4g773','v',41);"
            " setpref('d4g773','v',42);"
            " addpref('d4g773','w','x');"
            " g=getpref('d4g773'); all=getpref();"
            " pr=uigetpref('grp773','pref773','T','Q?',"
            "{'Yes','No'}); p=preferences();"
            " s=[getpref('d4g773','v') g.v all.d4g773.v"
            " strcmp(getpref('d4g773','w'),'x')"
            " strcmp(pr,'Yes')"
            " strcmp(getpref('grp773','pref773'),'Yes')"
            " p.Persisted p.PrefFileExists];"
            " setpref('grp773','pref773','No');"
            " s=[s strcmp(getpref('grp773','pref773'),"
            "'No')]; rmpref('grp773','pref773');"
            " s=[s ispref('grp773','pref773')];")
        np.testing.assert_allclose(
            val(e), [42, 42, 42, 1, 1, 1, 1, 1, 1, 0],
            rtol=1e-12, atol=1e-12)
        pref_file = os.path.join(
            tempfile.gettempdir(), "taraz_prefs773.json")
        with open(pref_file, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["prefs"]["d4g773"]["v"], 42)
        self.assertEqual(data["prefs"]["d4g773"]["w"], "x")

    def test_d5_genpath_scan_and_savepath_write(self):
        with tempfile.TemporaryDirectory() as root:
            for sub in ("sub1", "sub2/nested", "private",
                        "@cls", "+pkg"):
                os.makedirs(os.path.join(root, sub))
            e = env(f"p=genpath('{root}');"
                    f" q=genpath('{root}','sub2');"
                    " s=length(p);")
            parts = e["p"].split(os.pathsep)
            self.assertIn(root, parts)
            self.assertIn(os.path.join(root, "sub1"), parts)
            self.assertIn(
                os.path.join(root, "sub2", "nested"), parts)
            self.assertNotIn(
                os.path.join(root, "private"), parts)
            self.assertNotIn(
                os.path.join(root, "@cls"), parts)
            self.assertNotIn(
                os.path.join(root, "+pkg"), parts)
            qparts = e["q"].split(os.pathsep)
            self.assertNotIn(
                os.path.join(root, "sub2"), qparts)
            self.assertIn(os.path.join(root, "sub1"), qparts)
            target = os.path.join(root, "path773.txt")
            e = env(f"old=restoredefaultpath();"
                    f" rc=path2rc();"
                    f" s=[savepath('{target}')"
                    " rc.PathLength rc.NumPathEntries"
                    " strcmp(genpath('a/b'),'a/b')];")
            np.testing.assert_allclose(
                val(e), [0, 25, 1, 1],
                rtol=1e-12, atol=1e-12)
            with open(target, encoding="utf-8") as fh:
                self.assertIn("/simulated/matlab/toolbox",
                              fh.read())

    def test_d6_opengl_persisted_no_gpu(self):
        e = env(
            "gl=opengl('save','hardware');"
            " ri=rendererinfo(); t=bench(2);"
            " s=[gl.Software strcmp(gl.Mode,'hardware')"
            " gl.RealGPU strcmp(gl.Platform,'glnxa64')"
            " ri.Simulated ri.RealGPU sum(sum(t))];"
            " opengl('save','software');")
        np.testing.assert_allclose(
            val(e), [0, 1, 0, 1, 1, 0, 6],
            rtol=1e-12, atol=1e-12)
        pref_file = os.path.join(
            tempfile.gettempdir(), "taraz_prefs773.json")
        with open(pref_file, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["opengl"],
                             "software")

    def test_d7_honest_effect_fields(self):
        e = env(
            "addpref('d7g773','v',1);"
            " mo=more('off'); bp=beep('on');"
            " s=[setpref('d7g773','v',2)"
            " getpref('d7g773','v') mo.On"
            " mo.TerminalEffect mo.Simulated bp.On"
            " bp.SoundPlayed bp.Simulated];")
        np.testing.assert_allclose(
            val(e), [1, 2, 0, 0, 1, 1, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d8_new_names_real_lookup(self):
        e = env(
            "d=doc('mean'); d2=doc('nope773');"
            " h=helpwin('mean'); lf=lookfor('prefdir');"
            " ch=commandhistory();"
            " s=[d.Found d.HelpLength>0 d.Open d2.Found"
            " h.Found h.Open lf.NumMatches>=1"
            " length(lf.Matches)>=1 ch.NumEntries>=0"
            " ch.Open isstudent()];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=doc(773); s=h.Found;",
                "h=lookfor(); s=h.NumMatches;",
                "s=isstudent(1);",
                "v=getpref('nope773','p'); s=1;",
                "setpref('nope773','p',1); s=1;",
                "rmpref('nope773','p'); s=1;",
                "p=genpath(); s=length(p);",
                "h=opengl('save','bogus'); s=h.Software;",
                "s=computer('bogus');",
                "h=more('bogus'); s=h.On;",
                "h=beep('bogus'); s=h.On;"):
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

        for seed in (773, 1773, 2773):
            rng = random.Random(seed)
            for case in range(60):
                group = f"g{seed}x{case}"
                v = rng.uniform(-100, 100)
                default = rng.uniform(-5, 5)
                threads = rng.randint(1, 16)
                bench_n = rng.randint(1, 5)
                mode = rng.choice(["software", "hardware",
                                   "hardwarebasic",
                                   "autoselect"])
                folder = f"dir{case}/sub"
                src = (
                    f"addpref('{group}','v',0);"
                    f" setpref('{group}','v',{v!r});"
                    f" pr=preferences();"
                    f" vr=ver('matlab'); mem=memory();"
                    f" p1=maxNumCompThreads({threads});"
                    f" cur=maxNumCompThreads();"
                    f" old=restoredefaultpath();"
                    f" rc=path2rc(); t=bench({bench_n});"
                    f" gl=opengl('save','{mode}');"
                    f" mo=more('off'); bp=beep('on');"
                    f" d=doc('mean'); lf=lookfor('prefdir');"
                    f" ch=commandhistory();"
                    f" s=[getpref('{group}','v')"
                    f" getpref('{group}','missing',"
                    f"{default!r})"
                    f" ispref('{group}','v')"
                    f" ispref('{group}','nope')"
                    f" length(prefdir()) length(matlabroot())"
                    f" strcmp(computer('arch'),'glnxa64')"
                    f" islinux() ispc() vr.Simulated"
                    f" vr.NumNames license('test','MATLAB')"
                    f" mem.MemUsedMATLAB/2^28 mem.WindowsOnly"
                    f" cur rc.PathLength savepath()"
                    f" strcmp(genpath('{folder}'),'{folder}')"
                    f" sum(sum(t)) gl.Software mo.On bp.On"
                    f" pr.DialogOpen pr.PrefDirExists"
                    f" pr.Persisted d.Found d.Open"
                    f" isstudent() lf.NumMatches>=1"
                    f" ch.NumEntries>=0];")
                e = env(src)
                check(val(e), [
                    v, default, 1, 0, 25, 17, 1, 1, 0, 1,
                    32, 1, 1, 1, threads, 25, 0, 1, 6,
                    1 if mode == "software" else 0,
                    0, 1, 0, 0, 1, 1, 0, 0, 1, 1])
                cases += 1
        env("opengl('save','software'); s=1;")
        print(f"fuzz773 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_prefdir(self):
        # documented prefdir() is a real folder on disk;
        # simulated root does not exist (D1)
        e = env("s=exist(prefdir(),'dir');")
        self.assertEqual(val(e)[0], 7)

    @unittest.expectedFailure
    def test_pin_real_window(self):
        # documented preferences() opens the Preferences
        # dialog; simulated core opens nothing (D2)
        e = env("h=preferences(); s=h.DialogOpen;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_memory_platform(self):
        # documented memory() is Windows-only and errors
        # elsewhere; simulated core returns a struct (D3)
        with self.assertRaises(Exception):
            env("m=memory(); s=m.MemUsedMATLAB;")

    @unittest.expectedFailure
    def test_pin_matlab_prf_file(self):
        # documented preferences persist in matlab.prf
        # under prefdir(); here a JSON temp file (D4)
        e = env("addpref('d4pin773','v',1);"
                " s=exist(fullfile(prefdir(),'matlab.prf'),"
                "'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_pin_genpath_matlabroot(self):
        # documented genpath(matlabroot) lists the whole
        # installation tree; simulated root is a leaf (D5)
        e = env("s=length(genpath(matlabroot()))"
                "-length(matlabroot());")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_real_bench(self):
        # documented bench measures real execution times,
        # which differ per task; simulated times are
        # equal (D6)
        e = env("t=bench(1); s=max(t)-min(t);")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_no_output_forms(self):
        # documented beep() has no output argument;
        # simulated core returns a state struct (D7)
        with self.assertRaises(Exception):
            env("s=beep();")

    @unittest.expectedFailure
    def test_pin_dotted_matlab_api(self):
        # documented dotted matlab.* API remains absent
        # (D8)
        e = env("h=matlab.ui.Figure(); s=1;")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
