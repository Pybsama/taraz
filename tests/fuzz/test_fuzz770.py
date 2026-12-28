#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 770 Preferences/Environment core (Lane 2).

Candidates checked: MATLAB Coder, Simulink Coder,
Simulink Check and Polyspace had 3 plain names each in
the checked pool, Simulink Design Verifier 4, Simscape
Battery/Driveline/Fluids 4, DO/IEC Qualification kits 4,
Simulink Design Optimization 2, HDL Verifier 2
(hdlsetup already present), Simscape Multibody 3 and
the Motor/Powertrain/Vehicle/Aerospace blocksets 3;
their main APIs are dotted (coder.*, sdo.*, Advisor.*)
or block libraries, so all ten groups were rejected
below twenty.  Preferences/Environment, left eligible
by step 762, was chosen: 32 absent documented plain
names, absence verified against mr.BUILTINS before
building (total 6185 at the check, moving with parallel
lanes; 6217 = 6185+32 after); this file adds exactly
32 (five preference names were added in parallel by Lane 1 ext_compat769, whose version overrides this file; the guard follows the same documented addpref-creates/setpref-requires-existing contract).  Contracts from the official MathWorks reference:
prefdir(), getpref/setpref/addpref/rmpref/ispref with
group/pref/default, preferences(), matlabroot(), userpath
with reset, computer with arch and the three-output
maxSize/endian form, ispc/ismac/isunix/islinux, ver,
license test/checkout/inuse, inmem() two outputs, memory()
documented fields, maxNumCompThreads() previous value,
restoredefaultpath() old path, rehash options, matlabrc(),
path2rc(), savepath() status 0, genpath, bench time matrix,
whatsnew, opengl info/save, rendererinfo(), more/beep
on/off, commandwindow.  No real environment: no
preference file, search path, window, GPU, timing or
sound; an in-memory analytic core (preference registry,
simulated Linux constants, simulated path, state
counters).  Seeded fuzz (three seeds) compares against
independent closed-form references below.  Deviations
D1-D8 in fuzz770-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("prefdir getpref setpref addpref rmpref "
         "ispref preferences matlabroot userpath "
         "computer ispc ismac isunix islinux ver "
         "license inmem memory maxNumCompThreads "
         "restoredefaultpath rehash matlabrc path2rc "
         "savepath genpath bench whatsnew opengl "
         "rendererinfo more beep commandwindow").split()
REJECTED = ("prefDir getPref setPref addPref rmPref "
            "isPref matlabRoot userPath isPC isMac "
            "isUnix commandWindow").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


class TestFuzz770(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 32)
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
            "addpref('doc770','v',1);"
            " setpref('doc770','v',7);"
            " addpref('doc770','w','x');"
            " [c,m,en]=computer();"
            " p=userpath('reset');"
            " old=restoredefaultpath();"
            " s=[getpref('doc770','v')"
            " getpref('doc770','v')"
            " strcmp(getpref('doc770','w'),'x')"
            " getpref('doc770','missing',9)"
            " ispref('doc770','v') ispref('doc770','w')"
            " ispref('doc770','nope') length(prefdir())"
            " length(matlabroot())"
            " strcmp(p,'/simulated/user')"
            " strcmp(c,'GLNXA64')"
            " strcmp(computer('arch'),'glnxa64')"
            " strcmp(en,'L') ispc() ismac() isunix() islinux()"
            " license('test','MATLAB')"
            " license('checkout','Feat770')"
            " license('inuse','Feat770') savepath()"
            " strcmp(genpath('a/b'),'a/b')];")
        np.testing.assert_allclose(
            val(e),
            [7, 7, 1, 9, 1, 1, 0, 25, 17, 1, 1, 1, 1,
             0, 0, 1, 1, 1, 1, 1, 0, 1],
            rtol=1e-12, atol=1e-12)
        for src in (
                "s=getpref('nope770','v');",
                "s=setpref('nope770','v',1);",
                "s=rmpref('nope770','v');",
                "s=computer('bogus');",
                "v=ver('bogus'); s=v.Simulated;",
                "s=license('bogus','MATLAB');",
                "s=maxNumCompThreads(0);",
                "s=maxNumCompThreads(1.5);",
                "h=rehash('bogus'); s=h.Count;",
                "t=bench(0); s=sum(sum(t));",
                "h=opengl('save','bogus'); s=h.Software;",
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

        for seed in (770, 1770, 2770):
            rng = random.Random(seed)
            for case in range(90):
                group = f"g{seed}x{case}"
                word = "".join(rng.choice("abcXYZ09")
                               for _ in range(rng.randint(1, 9)))
                v = rng.uniform(-100, 100)
                vec = [rng.uniform(-10, 10) for _ in range(3)]
                default = rng.uniform(-5, 5)
                threads = rng.randint(1, 16)
                bench_n = rng.randint(1, 5)
                lines = rng.randint(5, 60)
                mode = rng.choice(["software", "hardware",
                                   "hardwarebasic",
                                   "autoselect"])
                folder = f"dir{case}/sub"
                feature = f"Feat{seed}x{case}"
                src = (
                    f"addpref('{group}','v',0);"
                    f" setpref('{group}','v',{v!r});"
                    f" addpref('{group}','w','{word}');"
                    f" addpref('{group}','vec',{fmt(vec)});"
                    f" pr=preferences();"
                    f" up=userpath('/u/{word}');"
                    f" up2=userpath('reset');"
                    f" [c,mx,en]=computer();"
                    f" vr=ver('matlab');"
                    f" [mm,xx]=inmem();"
                    f" mem=memory();"
                    f" p1=maxNumCompThreads({threads});"
                    f" cur=maxNumCompThreads();"
                    f" p2=maxNumCompThreads({threads + 1});"
                    f" cur2=maxNumCompThreads();"
                    f" old=restoredefaultpath();"
                    f" rc=path2rc(); rh=rehash('toolbox');"
                    f" rc2=matlabrc();"
                    f" t=bench({bench_n});"
                    f" wn=whatsnew('{word}');"
                    f" gl=opengl('save','{mode}');"
                    f" ri=rendererinfo();"
                    f" mo=more({lines}); mo2=more('off');"
                    f" bp=beep('on'); bp2=beep('off');"
                    f" cw=commandwindow();"
                    f" gv=getpref('{group}','vec');"
                    f" rm=rmpref('{group}','vec');"
                    f" s=[getpref('{group}','v')"
                    f" getpref('{group}','v')"
                    f" strcmp(getpref('{group}','w'),'{word}')"
                    f" gv"
                    f" getpref('{group}','missing',{default!r})"
                    f" ispref('{group}','v')"
                    f" ispref('{group}','w')"
                    f" pr.DialogOpen pr.PrefDirLength"
                    f" length(prefdir()) length(matlabroot())"
                    f" length(up)"
                    f" strcmp(up2,'/simulated/user')"
                    f" strcmp(c,'GLNXA64')"
                    f" strcmp(computer('arch'),'glnxa64')"
                    f" strcmp(en,'L') mx/(2^48-1)"
                    f" ispc() ismac() isunix() islinux()"
                    f" vr.Simulated vr.NumNames"
                    f" strcmp(vr.Name,'MATLAB')"
                    f" license('test','{feature}')"
                    f" license('checkout','{feature}')"
                    f" license('inuse','{feature}')"
                    f" length(mm) length(xx)"
                    f" mem.MemUsedMATLAB/2^28"
                    f" (mem.MemAvailableAllArrays"
                    f"+mem.MemUsedMATLAB)"
                    f"/mem.PhysicalMemoryTotal"
                    f" mem.MaxPossibleArrayBytes/2^48"
                    f" cur p2 cur2 rc.PathLength"
                    f" rc.NumPathEntries savepath()"
                    f" strcmp(genpath('{folder}'),'{folder}')"
                    f" length(genpath('{folder}'))"
                    f" rh.NumPathEntries rc2.Ran"
                    f" sum(sum(t)) t(1,1)"
                    f" wn.TopicLength wn.Open"
                    f" gl.Software strcmp(gl.Mode,'{mode}')"
                    f" ri.Simulated"
                    f" strcmp(ri.GraphicsRenderer,'simulated')"
                    f" mo.NumLines mo.On mo2.On"
                    f" bp.On bp2.On cw.Focused"
                    f" rm ispref('{group}','w')"
                    f" ispref('{group}','vec')];")
                e = env(src)
                check(val(e), [
                    v, v, 1, *vec, default, 1, 1, 0, 25, 25,
                    17, 3 + len(word), 1, 1, 1, 1, 1,
                    0, 0, 1, 1, 1, 32, 1, 1, 1, 1, 32, 0,
                    1, 1, 1, threads, threads, threads + 1,
                    25, 1, 0, 1, len(folder), 1, 1, 6,
                    1.0 / bench_n, len(word), 0,
                    1 if mode == "software" else 0, 1, 1, 1,
                    lines, 1, 0, 1, 0, 1, 1, 1, 0])
                cases += 1
        print(f"fuzz770 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_real_prefdir(self):
        # documented prefdir() is a real folder on disk;
        # simulated core returns a simulated path
        e = env("s=exist(prefdir(),'dir');")
        self.assertEqual(val(e)[0], 7)

    @unittest.expectedFailure
    def test_d2_real_window(self):
        # documented preferences() opens the Preferences
        # dialog; simulated core opens nothing
        e = env("h=preferences(); s=h.DialogOpen;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_memory_platform(self):
        # documented memory() is Windows-only and errors
        # elsewhere; simulated Linux core returns a struct
        with self.assertRaises(Exception):
            env("m=memory(); s=m.MemUsedMATLAB;")

    @unittest.expectedFailure
    def test_d4_prefs_persisted(self):
        # documented preferences() persist in a file under
        # prefdir(); simulated registry is in-memory only
        e = env("addpref('d4g770','v',1);"
                " s=exist(fullfile(prefdir(),'matlab.prf'),"
                "'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_d5_genpath_scan(self):
        # documented genpath returns the folder and its
        # subfolders; simulated core returns the leaf only
        e = env("s=length(genpath(matlabroot()))"
                "-length(matlabroot());")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d6_real_bench(self):
        # documented bench measures real execution times,
        # which differ per task; simulated times are equal
        e = env("t=bench(1); s=max(t)-min(t);")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d7_no_output_forms(self):
        # documented beep() has no output argument;
        # simulated core returns a state struct
        with self.assertRaises(Exception):
            env("s=beep();")

if __name__ == "__main__":
    unittest.main()
