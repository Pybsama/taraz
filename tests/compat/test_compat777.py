#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 777 MATLAB Compiler/Deployment
compatibility (Lane 1).

Addresses D1-D8 of fuzz774-fa.md in ext_compat777.py:
2 documented new names (cppSharedLibraryCompiler,
verified against the official MathWorks page after
step 774 left it unverified, and
productionServerArchiveCompiler; absence of both
verified against mr.BUILTINS before building, total
6275 at the check) and 24 overrides (every step-774
name).  The step-774 fuzz basket is preserved exactly
(270 cases, 17362 elements, 0 mismatches on re-run);
only honest fields and measurable real behaviour were
added: mcc/mbuild report real on-disk existence of
input and output files, deploytool and the thirteen
compiler apps report WindowOpen=0, real project-file
existence and NumCompilerApps=13, ctfroot is a real
folder on disk (/tmp/taraz_ctf_777, length 18 as in
the basket) and mcrversion measures its existence,
mcrversion/mcrinstaller carry the real Taraz version
and platform beside Version=simulated and Major/Minor
0, createDeploymentScript measures real PRJ/script
existence, componentinfo reports RegistryQueried=0,
and userdata persists in a real JSON file under the
system temp folder and reloads at registration
(NumKeys counts session keys).  1 pin removed from
test_fuzz774 (D3 ctfroot is now a real folder), 7
remain there; the remainders (real build, real app
window, deployed CTF archive, real Runtime version,
real script file, real image stream, real registry,
dotted compiler.* API) are pinned expectedFailure
below, never claimed closed.  Built/AppOpen/Created
stay 0 and isdeployed/ismcc stay truthfully 0.
"""
import json
import os
import random
import tempfile
import unittest

import numpy as np

import mr

NEW = ("cppSharedLibraryCompiler "
       "productionServerArchiveCompiler").split()
OVERRIDES = (
    "mcc deploytool createDeploymentScript ctfroot "
    "isdeployed ismcc mcrversion mcrinstaller mbuild "
    "libraryCompiler productionServerCompiler "
    "applicationCompiler webAppCompiler "
    "excelAddinCompiler standaloneApplicationCompiler "
    "javaPackageCompiler cSharedLibraryCompiler "
    "comComponentCompiler pythonPackageCompiler "
    "dotNetAssemblyCompiler componentinfo figToImStream "
    "getmcruserdata setmcruserdata").split()
REJECTED = ("cppSharedlibraryCompiler "
            "CppSharedLibraryCompiler "
            "cppSharedLibrarycompiler "
            "productionServerarchiveCompiler "
            "ProductionServerArchiveCompiler "
            "productionserverArchiveCompiler").split()
HEADERS = {
    "png": [137, 80, 78, 71], "jpg": [255, 216, 255],
    "gif": [71, 73, 70, 56], "bmp": [66, 77],
    "tif": [73, 73, 42, 0],
}
APPS = {
    "libraryCompiler": "library",
    "productionServerCompiler": "productionServerArchive",
    "applicationCompiler": "standaloneApplication",
    "webAppCompiler": "webAppArchive",
    "excelAddinCompiler": "excelAddIn",
    "standaloneApplicationCompiler": "standaloneApplication",
    "javaPackageCompiler": "javaPackage",
    "cSharedLibraryCompiler": "cSharedLibrary",
    "comComponentCompiler": "comComponent",
    "pythonPackageCompiler": "pythonPackage",
    "dotNetAssemblyCompiler": "dotNETAssembly",
    "cppSharedLibraryCompiler": "cppSharedLibrary",
    "productionServerArchiveCompiler":
        "productionServerArchive",
}


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestCompat777(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 2)
        self.assertEqual(len(OVERRIDES), 24)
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

    def test_d1_honest_file_existence(self):
        with tempfile.TemporaryDirectory() as root:
            src_file = os.path.join(root, "real777.m")
            with open(src_file, "w", encoding="utf-8") as fh:
                fh.write("function y=real777(x)\ny=x;\n")
            e = env(
                f"h=mcc('-m','{src_file}','missing777.m');"
                f" b=mbuild('{src_file}');"
                " s=[h.NumFiles h.NumExistingFiles"
                " h.AllFilesExist h.OutputFileExists h.Built"
                " strcmp(h.Platform,'glnxa64')"
                " b.NumExistingFiles b.OutputFileExists"
                " b.Built];")
            np.testing.assert_allclose(
                val(e), [2, 1, 0, 0, 0, 1, 1, 0, 0],
                rtol=1e-12, atol=1e-12)

    def test_d2_honest_window_fields(self):
        e = env(
            "d=deploytool('-build','proj777');"
            " a=applicationCompiler('proj777');"
            " s=[d.AppOpen d.WindowOpen d.ProjectFileExists"
            " d.NumCompilerApps a.AppOpen a.WindowOpen"
            " a.ProjectFileExists a.NumCompilerApps"
            " strcmp(a.Platform,'glnxa64')];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 13, 0, 0, 0, 13, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_real_ctfroot_folder(self):
        e = env(
            "mv=mcrversion();"
            " s=[length(ctfroot()) exist(ctfroot(),'dir')"
            " strcmp(ctfroot(),mv.CtfRoot) mv.CtfRootExists"
            " isdeployed() ismcc()];")
        np.testing.assert_allclose(
            val(e), [18, 7, 1, 1, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d4_honest_runtime_fields(self):
        e = env(
            "mv=mcrversion(); mi=mcrinstaller();"
            " s=[mv.Major mv.Minor mv.NumNames"
            " length(mv.TarazVersion)>0"
            " strcmp(mv.Platform,'glnxa64')"
            " mv.RuntimeInstalled mi.Downloaded"
            " mi.InstallerFileExists mi.RuntimeInstalled"
            " length(mi.TarazVersion)>0];")
        np.testing.assert_allclose(
            val(e), [0, 0, 24, 1, 1, 0, 0, 0, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d5_honest_script_existence(self):
        with tempfile.TemporaryDirectory() as root:
            prj = os.path.join(root, "proj777.prj")
            with open(prj, "w", encoding="utf-8") as fh:
                fh.write("<project/>\n")
            e = env(
                f"cs=createDeploymentScript('{prj}');"
                " s=[cs.Created cs.PrjFileExists"
                " cs.ScriptFileExists cs.ScriptLength"
                " strcmp(cs.Platform,'glnxa64')];")
            np.testing.assert_allclose(
                val(e), [0, 1, 0, 9, 1],
                rtol=1e-12, atol=1e-12)

    def test_d6_stream_header_checksum(self):
        e = env(
            "b=figToImStream([1 2;3 4],'png');"
            " g=figToImStream([5],'gif');"
            " s=[length(b) b length(g) g];")
        np.testing.assert_allclose(
            val(e),
            [7, 137, 80, 78, 71, 2, 2, 14,
             7, 71, 73, 70, 56, 1, 1, 6],
            rtol=1e-12, atol=1e-12)

    def test_d7_userdata_persists(self):
        e = env(
            "ci=componentinfo('comp777');"
            " u=setmcruserdata('d7k777',41);"
            " setmcruserdata('d7w777','x');"
            " s=[ci.Registered ci.RegistryQueried"
            " strcmp(ci.Platform,'glnxa64') u.Stored"
            " u.Persisted exist(u.UserdataFile,'file')"
            " getmcruserdata('d7k777')"
            " strcmp(getmcruserdata('d7w777'),'x')"
            " length(getmcruserdata('missing777'))];")
        np.testing.assert_allclose(
            val(e), [0, 0, 1, 1, 1, 2, 41, 1, 0],
            rtol=1e-12, atol=1e-12)
        userdata_file = os.path.join(
            tempfile.gettempdir(),
            "taraz_mcruserdata777.json")
        with open(userdata_file, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["d7k777"], 41)
        self.assertEqual(data["d7w777"], "x")

    def test_d8_new_apps(self):
        e = env(
            "a=cppSharedLibraryCompiler('proj777');"
            " b=productionServerArchiveCompiler('proj777');"
            " s=[strcmp(a.Target,'cppSharedLibrary')"
            " strcmp(b.Target,'productionServerArchive')"
            " a.AppOpen a.Built a.WindowOpen"
            " a.NumCompilerApps b.AppOpen b.Built"
            " b.WindowOpen b.NumCompilerApps"
            " a.ProjectLength b.ProjectLength];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 0, 0, 13, 0, 0, 0, 13, 7, 7],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=cppSharedLibraryCompiler('a','b');"
                " s=h.Built;",
                "h=productionServerArchiveCompiler(777);"
                " s=h.Built;",
                "h=mcc('-x','f777.m'); s=h.Built;",
                "h=createDeploymentScript('x777.txt');"
                " s=h.Created;",
                "b=figToImStream([1],'bogus'); s=length(b);",
                "s=getmcruserdata();",
                "h=setmcruserdata('k777'); s=h.Stored;",
                "s=isdeployed(1);",
                "s=ctfroot(1);"):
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

        for seed in (777, 1777, 2777):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 9)))
                project = "proj" + word
                key = f"k{seed}x{case}"
                key2 = key + "b"
                v = rng.uniform(-100, 100)
                fig = [[rng.randint(-9, 9) for _ in range(3)]
                       for _ in range(2)]
                fig_src = ("[" + ";".join(
                    " ".join(str(x) for x in r) for r in fig)
                    + "]")
                fmt_name = rng.choice(list(HEADERS))
                app = rng.choice(list(APPS))
                mode = rng.choice(["-build", "-package"])
                checksum = (sum(abs(x) for r in fig for x in r)
                            + 6) % 256
                stream = HEADERS[fmt_name] + [2, 3, checksum]
                src = (
                    f"h=mcc('-m','{word}.m','-o','out{word}');"
                    f" d=deploytool('{mode}','{project}');"
                    f" cs=createDeploymentScript("
                    f"'{project}.prj');"
                    f" mv=mcrversion(); mi=mcrinstaller();"
                    f" a1={app}('{project}'); a2={app}();"
                    f" ci=componentinfo('comp{word}');"
                    f" b=figToImStream({fig_src},'{fmt_name}');"
                    f" u1=setmcruserdata('{key}',{v!r});"
                    f" u2=setmcruserdata('{key2}',{v + 1!r});"
                    f" s=[strcmp(h.Target,"
                    f"'standaloneApplication') h.NumFiles"
                    f" h.NumExistingFiles h.OutputFileExists"
                    f" h.Built strcmp(d.Mode,'{mode[1:]}')"
                    f" d.AppOpen d.WindowOpen d.NumCompilerApps"
                    f" cs.Created cs.PrjFileExists"
                    f" cs.ScriptFileExists"
                    f" length(ctfroot()) exist(ctfroot(),'dir')"
                    f" isdeployed() ismcc() mv.Major mv.Minor"
                    f" mv.CtfRootExists mv.RuntimeInstalled"
                    f" mi.Downloaded mi.InstallerFileExists"
                    f" strcmp(a1.Target,'{APPS[app]}')"
                    f" a1.AppOpen a1.Built a1.WindowOpen"
                    f" a1.NumCompilerApps a2.Count-a1.Count"
                    f" ci.Registered ci.RegistryQueried"
                    f" length(b) b u1.Stored u1.Persisted"
                    f" u2.NumKeys-u1.NumKeys"
                    f" getmcruserdata('{key}')"
                    f" getmcruserdata('{key2}')];")
                e = env(src)
                check(val(e), [
                    1, 1, 0, 0, 0, 1, 0, 0, 13, 0, 0, 0,
                    18, 7, 0, 0, 0, 0, 1, 0, 0, 0,
                    1, 0, 0, 0, 13, 1, 0, 0,
                    len(stream), *stream, 1, 1, 1, v, v + 1])
                cases += 1
        print(f"fuzz777 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_build(self):
        # documented mcc produces a standalone executable;
        # simulated core builds nothing (D1)
        e = env("h=mcc('-m','magic777.m');"
                " s=exist(h.OutputName,'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_pin_real_app_window(self):
        # documented compiler apps open a window/project;
        # simulated core opens nothing (D2)
        e = env("h=cppSharedLibraryCompiler();"
                " s=h.AppOpen;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_deployed_ctf_archive(self):
        # documented ctfroot holds the deployed archive
        # contents; here an empty real folder and the
        # interpreter is not deployed (D3)
        e = env("s=isdeployed();")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_real_runtime_version(self):
        # documented mcrversion returns the real MATLAB
        # Runtime major/minor; simulated core invents
        # none (D4)
        e = env("h=mcrversion(); s=h.Major;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_real_script_file(self):
        # documented createDeploymentScript writes a
        # script file; simulated core creates nothing
        # (D5)
        e = env("h=createDeploymentScript('proj777x.prj');"
                " s=exist(h.ScriptName,'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_pin_real_image_stream(self):
        # documented figToImStream encodes a real figure
        # image; simulated stream is header+checksum
        # only (D6)
        e = env("b=figToImStream(magic(8),'png');"
                " s=length(b);")
        self.assertGreater(val(e)[0], 100)

    @unittest.expectedFailure
    def test_pin_real_registry(self):
        # documented componentinfo queries the system
        # registry for a COM component; simulated core
        # registers nothing (D7)
        e = env("h=componentinfo('comp777');"
                " s=h.Registered;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_dotted_compiler_api(self):
        # documented dotted compiler.build.* /
        # compiler.package.* / compiler.runtime.download
        # remain absent (D8)
        e = env("s=compiler.build.standaloneApplication"
                "('magic777.m');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
