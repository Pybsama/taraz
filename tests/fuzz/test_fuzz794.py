#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 794 Simulink PLC Coder (Lane 2).

Simulink PLC Coder had zero mentions in PHASES-fa.md
and was never fuzzed: 10 documented absent plain names
counted from official MathWorks pages, this step
builds the eight core names plcgeneratecode,
plcopenconfigset, plccoderpref, plcimportladder,
plcladderlib, plcladderoption, plcloadtypes,
plccleartypes.  Absence of all ten verified against
mr.BUILTINS before building (total 6385 at the check,
moving with parallel lanes; this file adds exactly 8).
Two more documented plain names remain absent and
unbuilt: plccoderdemos, plcgeneraterunnertb.
Contracts from official MathWorks pages:
plcgeneratecode(system) generates Structured Text or
Ladder Diagram (L5X) for an atomic subsystem and
returns a cell array of generated file names;
plcopenconfigset(system) opens the Configuration
Parameters dialog; plccoderpref with no argument
shows preferences, with plctargetide /
plctargetidepaths / plctargetlist reads and with a
second value sets, factory default IDE codesys23;
plcimportladder(file,'OpenModel','On') imports an
L5X file into a Simulink model; plcladderlib opens
the ladder block library; plcladderoption(system,
option,value) sets FastSim/Animation on/off;
plcloadtypes loads custom ladder types and
plccleartypes clears them.  The plural
plcladderoptions seen in one official example is
rejected against the singular plcladderoption of the
See Also lists and catalogued in D8; no dotted or
undocumented name faked.  No real engine: no code is
generated, no file read or imported, no dialog or
library opened, no preference/option/type set, loaded
or cleared; Generated/Opened/Changed/Imported/
Applied/Loaded/Cleared/NumFiles/NumBlocks/NumTypes
are always 0 and no success is faked.  An in-memory
analytic core (path/leaf/directive/option parsing,
Simulated 1).  Seeded fuzz (three seeds) compares
against the independent closed-form reference below.
Deviations D1-D8 in fuzz794-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("plcgeneratecode plcopenconfigset "
         "plccoderpref plcimportladder plcladderlib "
         "plcladderoption plcloadtypes "
         "plccleartypes").split()
REJECTED = ("Plcgeneratecode plcGenerateCode "
            "plcgeneratecodes plcopenconfigsets "
            "plcCoderPref plccoderprefs "
            "plcimportladders plcladderlibs "
            "plcladderoptions plcloadtype "
            "plccleartype plcgeneratecod").split()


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


class TestFuzz794(unittest.TestCase):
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
            "g=plcgeneratecode('demo794/ctrl794');"
            " o=plcopenconfigset('demo794/ctrl794');"
            " p0=plccoderpref();"
            " p1=plccoderpref('plctargetide',"
            "'rslogix5000');"
            " p2=plccoderpref('plctargetlist',"
            "'default');"
            " i1=plcimportladder('demo794.L5X',"
            "'OpenModel','On');"
            " i0=plcimportladder('x794.L5X');"
            " lib=plcladderlib();"
            " opt=plcladderoption('demo794/ctrl794',"
            "'Animation','off');"
            " lt=plcloadtypes(); ct=plccleartypes();"
            " s=[g.NumArgs g.PathLength g.PathDepth"
            " g.LeafLength g.BaseLength g.NumFiles"
            " g.Generated"
            " o.NumArgs o.PathLength o.Opened"
            " p0.NumArgs p0.HasDirective"
            " p0.DirectiveCode p0.HasValue"
            " p0.DefaultIdeLength p0.Changed"
            " p1.NumArgs p1.DirectiveLength"
            " p1.DirectiveCode p1.ValueLength"
            " p1.IsDefault"
            " p2.DirectiveCode p2.DirectiveLength"
            " p2.IsDefault"
            " i1.NumArgs i1.FileLength i1.BaseLength"
            " i1.HasOpenModel i1.OpenModelCode"
            " i1.Imported"
            " i0.NumArgs i0.HasOpenModel"
            " i0.OpenModelCode"
            " lib.NumArgs lib.LibraryLength"
            " lib.NumBlocks lib.Opened"
            " opt.NumArgs opt.PathLength opt.PathDepth"
            " opt.OptionCode opt.OptionLength"
            " opt.ValueCode opt.Applied"
            " lt.NumArgs lt.NumTypes lt.Loaded"
            " ct.NumArgs ct.NumTypes ct.Cleared];")
        np.testing.assert_allclose(
            val(e),
            [1, 15, 1, 7, 7, 0, 0,
             1, 15, 0,
             0, 0, 0, 0, 9, 0,
             2, 12, 1, 11, 0,
             3, 13, 1,
             3, 11, 7, 1, 1, 0,
             1, 0, 0,
             0, 12, 0, 0,
             3, 15, 1, 2, 9, 0, 0,
             0, 0, 0,
             0, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=plcgeneratecode(); s=h.Generated;",
                "h=plcgeneratecode(42); s=h.Generated;",
                "h=plcopenconfigset('a794','b794');"
                " s=h.Opened;",
                "h=plcopenconfigset(42); s=h.Opened;",
                "h=plccoderpref('bogus794');"
                " s=h.Changed;",
                "h=plccoderpref('plctargetide','a794',"
                "'b794'); s=h.Changed;",
                "h=plcimportladder(); s=h.Imported;",
                "h=plcimportladder('x794.L5X',"
                "'OpenModel'); s=h.Imported;",
                "h=plcimportladder('x794.L5X',"
                "'Bogus','On'); s=h.Imported;",
                "h=plcimportladder('x794.L5X',"
                "'OpenModel','Maybe'); s=h.Imported;",
                "h=plcladderlib('x794'); s=h.Opened;",
                "h=plcladderoption('demo794','FastSim');"
                " s=h.Applied;",
                "h=plcladderoption('demo794','Bogus',"
                "'on'); s=h.Applied;",
                "h=plcladderoption('demo794','FastSim',"
                "'maybe'); s=h.Applied;",
                "h=plcloadtypes('x794'); s=h.Loaded;",
                "h=plccleartypes('x794'); s=h.Cleared;"):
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

        directives = [("", 0), ("plctargetide", 1),
                      ("plctargetidepaths", 2),
                      ("plctargetlist", 3)]
        options = [("FastSim", 1), ("Animation", 2)]
        for seed in (794, 1794, 2794):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                prefix = rng.choice(
                    ["", "dir794/", "a/b794/"])
                system = prefix + "m" + word + "/c" + word
                fname = prefix + "f" + word + ".L5X"
                directive, dcode = rng.choice(directives)
                pref_value = rng.choice(
                    ["", "default", "codesys23",
                     "rslogix5000", "v" + word]) \
                    if directive else ""
                open_choice = rng.randint(0, 2)
                option, ocode = rng.choice(options)
                opt_value = rng.choice(["on", "off"])
                # independent closed-form reference
                sleaf, sbase, sdepth = parts(system)
                fleaf, fbase, fdepth = parts(fname)
                want = [
                    # plcgeneratecode(system)
                    1, len(system), sdepth, len(sleaf),
                    len(sbase), csum(system), 0, 0, 1,
                    # plcopenconfigset(system)
                    1, len(system), sdepth, len(sleaf),
                    len(sbase), csum(system), 0, 1,
                    # plccoderpref([directive[,value]])
                    bool(directive) + bool(pref_value),
                    bool(directive), len(directive),
                    dcode, bool(pref_value),
                    len(pref_value),
                    pref_value == "default", 9,
                    csum(directive + pref_value), 0, 1,
                    # plcimportladder(file[,'OpenModel',v])
                    1 + (2 if open_choice else 0),
                    len(fname), len(fleaf), len(fbase),
                    fdepth, bool(open_choice),
                    open_choice, csum(fname), 0, 1,
                    # plcladderlib()
                    0, 12, csum("plcladderlib"), 0, 0, 1,
                    # plcladderoption(system,option,value)
                    3, len(system), sdepth, len(sleaf),
                    ocode, len(option),
                    opt_value == "on",
                    csum(system + option + opt_value),
                    0, 1,
                    # plcloadtypes()
                    0, csum("plcloadtypes"), 0, 0, 1,
                    # plccleartypes()
                    0, csum("plccleartypes"), 0, 0, 1,
                ]
                if directive:
                    p_src = f"'{directive}'" + (
                        f",'{pref_value}'"
                        if pref_value else "")
                else:
                    p_src = ""
                i_src = ""
                if open_choice:
                    i_src = ",'OpenModel','" + (
                        "On" if open_choice == 1
                        else "Off") + "'"
                src_code = (
                    f"g=plcgeneratecode('{system}');"
                    f" o=plcopenconfigset('{system}');"
                    f" p=plccoderpref({p_src});"
                    f" i=plcimportladder('{fname}'{i_src});"
                    " lib=plcladderlib();"
                    f" opt=plcladderoption('{system}',"
                    f"'{option}','{opt_value}');"
                    " lt=plcloadtypes();"
                    " ct=plccleartypes();"
                    " s=[g.NumArgs g.PathLength g.PathDepth"
                    " g.LeafLength g.BaseLength g.Checksum"
                    " g.NumFiles g.Generated g.Simulated"
                    " o.NumArgs o.PathLength o.PathDepth"
                    " o.LeafLength o.BaseLength o.Checksum"
                    " o.Opened o.Simulated"
                    " p.NumArgs p.HasDirective"
                    " p.DirectiveLength p.DirectiveCode"
                    " p.HasValue p.ValueLength p.IsDefault"
                    " p.DefaultIdeLength p.Checksum"
                    " p.Changed p.Simulated"
                    " i.NumArgs i.FileLength i.LeafLength"
                    " i.BaseLength i.PathDepth"
                    " i.HasOpenModel i.OpenModelCode"
                    " i.Checksum i.Imported i.Simulated"
                    " lib.NumArgs lib.LibraryLength"
                    " lib.Checksum lib.NumBlocks lib.Opened"
                    " lib.Simulated"
                    " opt.NumArgs opt.PathLength"
                    " opt.PathDepth opt.LeafLength"
                    " opt.OptionCode opt.OptionLength"
                    " opt.ValueCode opt.Checksum"
                    " opt.Applied opt.Simulated"
                    " lt.NumArgs lt.Checksum lt.NumTypes"
                    " lt.Loaded lt.Simulated"
                    " ct.NumArgs ct.Checksum ct.NumTypes"
                    " ct.Cleared ct.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz794 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented plcgeneratecode returns a cell
        # array of generated file names; analytic core
        # returns a struct
        e = env("f=plcgeneratecode('demo794/ctrl794');"
                " s=f;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_real_codegen(self):
        # documented plcgeneratecode generates real
        # Structured Text / L5X files; Generated is 0
        e = env("h=plcgeneratecode('demo794/ctrl794');"
                " s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_config_dialog(self):
        # documented plcopenconfigset opens the real
        # Configuration Parameters dialog; Opened is 0
        e = env("h=plcopenconfigset('demo794/ctrl794');"
                " s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_pref_persistence(self):
        # documented plccoderpref set then get returns
        # the set IDE; analytic core keeps no state
        e = env("plccoderpref('plctargetide',"
                "'rslogix5000');"
                " q=plccoderpref('plctargetide');"
                " s=q.ValueLength;")
        self.assertEqual(val(e)[0], 11)

    @unittest.expectedFailure
    def test_d5_ladder_import(self):
        # documented plcimportladder reads the L5X file
        # and builds a Simulink model; Imported is 0
        e = env("h=plcimportladder('demo794.L5X',"
                "'OpenModel','On'); s=h.Imported;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_library_and_types(self):
        # documented plcladderlib opens the library and
        # plcloadtypes loads types; Opened/Loaded are 0
        e = env("h=plcladderlib(); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d7_ladder_option_apply(self):
        # documented plcladderoption applies FastSim/
        # Animation to the model; Applied is 0
        e = env("h=plcladderoption('demo794','FastSim',"
                "'on'); s=h.Applied;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_and_plural_absent(self):
        # documented plccoderdemos/plcgeneraterunnertb
        # remain unbuilt and the plural
        # plcladderoptions remains absent
        e = env("s=plcladderoptions('demo794',"
                "'FastSim','on');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
