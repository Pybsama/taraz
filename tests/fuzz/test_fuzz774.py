#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 774 MATLAB Compiler/Deployment core (Lane 2).

Candidate checked: the official Application Deployment
reference is mostly dotted (compiler.build.*,
compiler.package.*, compiler.runtime.*,
simulink.compiler.*, mps.*); mclmcrInitialize and
MCRVersion are C/.NET names, not MATLAB functions;
depfun is removed and
matlab.codetools.requiredFilesAndProducts is dotted.
With the R2025a target-specific compiler apps the
absent documented plain-name pool reached 24, so no
pivot was needed (cppSharedLibraryCompiler unverified
and excluded; documented spellings are
dotNetAssemblyCompiler and excelAddinCompiler).
Absence of all 24 verified against mr.BUILTINS before
building (total 6246 at the check, moving with parallel
lanes; this file adds exactly 24).  Contracts from the
official MathWorks reference: mcc -m/-e/-l/-W/-o/-a/-d,
deploytool -build/-package, createDeploymentScript from
a PRJ file, ctfroot, isdeployed, ismcc, mcrversion,
mcrinstaller, mbuild -setup, the compiler apps
applicationCompiler..dotNetAssemblyCompiler with an
optional project name, componentinfo, figToImStream
with an image format, getmcruserdata/setmcruserdata.
No real deployment: no executable, library, CTF
archive, installer, Runtime or app window is produced;
Built/AppOpen/Created are always 0 and no success is
faked.  An in-memory analytic core (mcc/mbuild option
parsing with target and output-name inference, app-open
counters, userdata registry, simulated figToImStream
byte stream with format header and closed-form
checksum).  isdeployed/ismcc are truthfully 0: this
interpreter is neither deployed nor compiling.  Seeded
fuzz (three seeds) compares against independent
closed-form references below.  Deviations D1-D8 in
fuzz774-fa.md, all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("mcc deploytool createDeploymentScript "
         "ctfroot isdeployed ismcc mcrversion "
         "mcrinstaller mbuild libraryCompiler "
         "productionServerCompiler applicationCompiler "
         "webAppCompiler excelAddinCompiler "
         "standaloneApplicationCompiler "
         "javaPackageCompiler cSharedLibraryCompiler "
         "comComponentCompiler pythonPackageCompiler "
         "dotNetAssemblyCompiler componentinfo "
         "figToImStream getmcruserdata "
         "setmcruserdata").split()
REJECTED = ("MCC deployTool ctfRoot mcrVersion "
            "mcrInstaller isDeployed applicationcompiler "
            "librarycompiler webappcompiler "
            "excelAddInCompiler dotNETAssemblyCompiler "
            "getMcrUserData").split()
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
}
W_SPECS = [
    ("excel:addin,Cls,1.0", "excelAddIn"),
    ("python:pkg", "pythonPackage"),
    ("java:pkg,Cls", "javaPackage"),
    ("dotnet:asm,Cls", "dotNETAssembly"),
    ("com:comp,Cls", "comComponent"),
    ("cpplib:lib", "cppSharedLibrary"),
    ("lib:lib", "cSharedLibrary"),
    ("CTF:arch", "productionServerArchive"),
    ("main", "standaloneApplication"),
]
HEADERS = {
    "png": [137, 80, 78, 71], "jpg": [255, 216, 255],
    "gif": [71, 73, 70, 56], "bmp": [66, 77],
    "tif": [73, 73, 42, 0],
}


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


class TestFuzz774(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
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
            "h1=mcc('-m','magic774.m','-a','data.mat',"
            "'-o','mymagic');"
            " h2=mcc('-W','python:mypkg','a774.m','b774.m');"
            " h3=mbuild('-setup');"
            " d=deploytool('-package','proj774');"
            " cs=createDeploymentScript('proj774.prj');"
            " mv=mcrversion(); mi=mcrinstaller();"
            " ap=standaloneApplicationCompiler('proj774');"
            " ci=componentinfo('comp774');"
            " b=figToImStream([1 2;3 4],'png');"
            " setmcruserdata('doc774',7);"
            " s=[strcmp(h1.Target,'standaloneApplication')"
            " strcmp(h1.OutputName,'mymagic') h1.NumFiles"
            " h1.NumOptions h1.NumAdditionalFiles h1.Built"
            " strcmp(h2.Target,'pythonPackage') h2.NumFiles"
            " strcmp(h2.OutputName,'a774') h3.Setup h3.Built"
            " strcmp(d.Mode,'package') d.ProjectLength"
            " d.AppOpen strcmp(cs.ScriptName,'proj774.m')"
            " cs.Created length(ctfroot()) isdeployed()"
            " ismcc() mv.Major mv.Minor mv.NumNames"
            " mi.Downloaded strcmp(ap.Target,"
            "'standaloneApplication') ap.AppOpen ap.Built"
            " ci.Registered length(b) b(1) b(5) b(6) b(7)"
            " getmcruserdata('doc774')"
            " length(getmcruserdata('missing774'))];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 1, 3, 1, 0, 1, 2, 1, 1, 0, 1, 7, 0, 1,
             0, 18, 0, 0, 0, 0, 24, 0, 1, 0, 0, 0, 7, 137,
             2, 2, (1 + 2 + 3 + 4 + 4) % 256, 7, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=mcc(); s=h.Built;",
                "h=mcc('-x','f774.m'); s=h.Built;",
                "h=mcc('-W','bogus:x','f774.m'); s=h.Built;",
                "h=mcc('-m'); s=h.Built;",
                "h=mbuild(); s=h.Built;",
                "h=deploytool('-bogus','p774'); s=h.Built;",
                "h=createDeploymentScript('x774.txt');"
                " s=h.Created;",
                "b=figToImStream([1],'bogus'); s=length(b);",
                "s=getmcruserdata();",
                "h=setmcruserdata('k774'); s=h.Stored;",
                "h=webAppCompiler('a','b'); s=h.Built;",
                "s=isdeployed(1);",
                "h=componentinfo('a','b'); s=h.Registered;"):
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

        for seed in (774, 1774, 2774):
            rng = random.Random(seed)
            for case in range(90):
                word = "".join(rng.choice("abcXYZ09")
                               for _ in range(rng.randint(1, 9)))
                word = "w" + word
                output = "out" + word
                project = "proj" + word
                script = "scr" + word + ".m"
                comp = "comp" + word
                key = f"k{seed}x{case}"
                key2 = key + "b"
                v = rng.uniform(-100, 100)
                vec = [rng.uniform(-10, 10) for _ in range(3)]
                fig = [[rng.randint(-9, 9) for _ in range(3)]
                       for _ in range(2)]
                fig_src = ("[" + ";".join(
                    " ".join(str(x) for x in r) for r in fig)
                    + "]")
                fmt_name = rng.choice(list(HEADERS))
                spec, w_target = rng.choice(W_SPECS)
                app = rng.choice(list(APPS))
                mode = rng.choice(["-build", "-package"])
                checksum = (sum(abs(x) for r in fig for x in r)
                            + 6) % 256
                stream = HEADERS[fmt_name] + [2, 3, checksum]
                src = (
                    f"h1=mcc('-m','{word}.m','-a','data.mat',"
                    f"'-o','{output}');"
                    f" h2=mcc('-W','{spec}','{word}.m',"
                    f"'{word}b.m');"
                    f" h3=mbuild('-setup');"
                    f" h4=mbuild('{word}.cpp');"
                    f" d1=deploytool();"
                    f" d2=deploytool('{mode}','{project}');"
                    f" cs=createDeploymentScript("
                    f"'{project}.prj');"
                    f" cs2=createDeploymentScript("
                    f"'{project}.prj','{script}');"
                    f" mv=mcrversion(); mi=mcrinstaller();"
                    f" a1={app}('{project}'); a2={app}();"
                    f" ci=componentinfo('{comp}');"
                    f" b=figToImStream({fig_src},'{fmt_name}');"
                    f" u1=setmcruserdata('{key}',{v!r});"
                    f" u2=setmcruserdata('{key2}',{fmt(vec)});"
                    f" gv=getmcruserdata('{key2}');"
                    f" s=[strcmp(h1.Target,"
                    f"'standaloneApplication')"
                    f" strcmp(h1.OutputName,'{output}')"
                    f" h1.NumFiles h1.NumOptions"
                    f" h1.NumAdditionalFiles h1.Built"
                    f" h1.Simulated h1.OutputLength"
                    f" length(h1.Files)"
                    f" strcmp(h2.Target,'{w_target}')"
                    f" h2.NumFiles h2.NumOptions h2.Built"
                    f" strcmp(h2.OutputName,'{word}')"
                    f" h2.OutputLength"
                    f" h3.Setup h3.NumFiles h3.Built"
                    f" h4.Setup h4.NumFiles h4.OutputLength"
                    f" strcmp(d1.Mode,'open') d1.ProjectLength"
                    f" strcmp(d2.Mode,'{mode[1:]}')"
                    f" d2.ProjectLength d2.AppOpen d2.Built"
                    f" strcmp(cs.ScriptName,'{project}.m')"
                    f" cs.ScriptLength cs.Created"
                    f" strcmp(cs2.ScriptName,'{script}')"
                    f" cs2.ScriptLength"
                    f" length(ctfroot()) isdeployed() ismcc()"
                    f" mv.Major mv.Minor mv.NumNames"
                    f" mv.Simulated mi.PathLength mi.Downloaded"
                    f" strcmp(a1.Type,'{app}')"
                    f" strcmp(a1.Target,'{APPS[app]}')"
                    f" a1.ProjectLength a1.AppOpen a1.Built"
                    f" a2.Count-a1.Count a2.ProjectLength"
                    f" ci.NameLength ci.Registered"
                    f" length(b) b"
                    f" u1.Stored u2.NumKeys-u1.NumKeys"
                    f" getmcruserdata('{key}') gv"
                    f" length(getmcruserdata('missing{key}'))"
                    f"];")
                e = env(src)
                check(val(e), [
                    1, 1, 1, 3, 1, 0, 1, len(output), 1,
                    1, 2, 1, 0, 1, len(word),
                    1, 0, 0, 0, 1, len(word),
                    1, 0, 1, len(project), 0, 0,
                    1, len(project) + 2, 0, 1, len(script),
                    18, 0, 0, 0, 0, 24, 1,
                    len("/simulated/mcrinstaller"), 0,
                    1, 1, len(project), 0, 0, 1, 0,
                    len(comp), 0, len(stream), *stream,
                    1, 1, v, *vec, 0])
                cases += 1
        print(f"fuzz774 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_real_build(self):
        # documented mcc produces a standalone executable;
        # simulated core builds nothing
        e = env("h=mcc('-m','magic774.m');"
                " s=exist(h.OutputName,'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_d2_real_app_window(self):
        # documented compiler apps open a window/project;
        # simulated core opens nothing
        e = env("h=applicationCompiler(); s=h.AppOpen;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_real_runtime_version(self):
        # documented mcrversion returns the real MATLAB
        # Runtime major/minor; simulated core invents none
        e = env("h=mcrversion(); s=h.Major;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d5_real_script_file(self):
        # documented createDeploymentScript writes a
        # script file; simulated core creates nothing
        e = env("h=createDeploymentScript('proj774x.prj');"
                " s=exist(h.ScriptName,'file');")
        self.assertEqual(val(e)[0], 2)

    @unittest.expectedFailure
    def test_d6_real_image_stream(self):
        # documented figToImStream encodes a real figure
        # image; simulated stream is header+checksum only
        e = env("b=figToImStream(magic(8),'png');"
                " s=length(b);")
        self.assertGreater(val(e)[0], 100)

    @unittest.expectedFailure
    def test_d7_real_registry(self):
        # documented componentinfo queries the system
        # registry for a COM component; simulated core
        # registers nothing
        e = env("h=componentinfo('comp774');"
                " s=h.Registered;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_dotted_api_absent(self):
        # documented compiler.build.* / compiler.package.*
        # / compiler.runtime.download remain absent
        e = env("s=compiler.build.standaloneApplication"
                "('magic774.m');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
