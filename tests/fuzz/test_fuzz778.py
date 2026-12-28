#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 778 MATLAB Unit Testing core (Lane 2).

First candidate checked, no pivot needed: MATLAB Unit
Testing was not previously fuzzed as a family (grep of
fuzz*-fa.md / compat*-fa.md titles; incidental Python
unittest mentions are not the family).  Later candidates
are dotted (Simulink Test sltest.*, DDS dds.*, Report
Generator mlreportgen.*) or already fuzzed (Data
Acquisition step 690, Instrument Control 686, Vehicle
Network 558, ROS 698).  Within the family the classes
are dotted (matlab.unittest.TestCase/TestSuite/
TestRunner, constraints, plugins, selectors, fixtures,
matlab.perftest.*, matlab.mock.*) and stay honestly
absent; the documented plain names are plentiful:
functiontests, testsuite, testrunner, runperf and
about 25 qualification methods for each of verify /
assume / assert / fatalAssert (official MathWorks
table).  Part came earlier in ext_phase627 (verifyEqual,
verifyTrue, runtests, ...; its verifyGreaterThanOrEqualTo
/ verifyLessThanOrEqualTo are misspellings of the
documented ...OrEqual forms).  Absence of all 24 names
verified against mr.BUILTINS before building (total
6275 at the check, moving with parallel lanes; this
file adds exactly 24).  Contracts from official
MathWorks pages: functiontests from a cell array of
local-function handles (test names start or end with
test; setup/teardown are fixtures), testsuite,
testrunner, runperf (5 warmup runs, 4 to 256
measurements in the performance framework), and the
qualifications with their documented meaning (verify
records and continues, assume filters, assert stops
the test, fatalAssert stops the session).  No real
framework: no test file is discovered, no test runs,
no time is measured; Ran/Measured are always 0 and no
success is faked.  An in-memory analytic core (test /
fixture counting from names, analytic suite / runner /
runperf structs, standalone qualifications following
the phase627 convention: verify/assume return
[ok, msg], assert/fatalAssert throw on failure, no
leading testCase argument).  Seeded fuzz (three
seeds) compares against independent closed-form
references below.  Deviations D1-D8 in fuzz778-fa.md,
all pinned expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("functiontests testsuite testrunner runperf "
         "verifyNotEqual verifyLessThanOrEqual "
         "verifyGreaterThanOrEqual verifyNumElements "
         "verifyInstanceOf verifyWarning "
         "verifyWarningFree verifyReturnsTrue "
         "verifyThat verifyFail verifyMatches "
         "verifySameHandle verifyNotSameHandle "
         "assertTrue assertFalse assertNotEqual "
         "assumeEqual assumeTrue fatalAssertEqual "
         "fatalAssertTrue").split()
REJECTED = ("FunctionTests testSuite testRunner runPerf "
            "verifyNotequal verifyLESSTHANOREQUAL "
            "asserttrue assumeequal fatalassertequal "
            "verifywarningfree verifyMatch "
            "testSuites").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestFuzz778(unittest.TestCase):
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
            "h=functiontests({'testOne778','setup',"
            "'twoTest','helper','teardownOnce'});"
            " su=testsuite('MyTest778',h);"
            " rn=testrunner('textoutput');"
            " rp=runperf('MyTest778');"
            " [ok1,m1]=verifyNotEqual([1 2],[1 3]);"
            " [ok2,m2]=verifyLessThanOrEqual([1 2],[2 5]);"
            " [ok3,m3]=verifyGreaterThanOrEqual([2 3],[0 2]);"
            " [ok4,m4]=verifyNumElements([1 2;3 4],4);"
            " [ok5,m5]=verifyInstanceOf(3,'numeric');"
            " [ok6,m6]=verifyWarning(@() warning('t778:x',"
            "'w'),'t778:x');"
            " [ok7,m7]=verifyWarningFree(@() 1);"
            " [ok8,m8]=verifyReturnsTrue(@() 1<2);"
            " [ok9,m9]=verifyThat(3,@(v) v>0);"
            " [ok10,m10]=verifyFail();"
            " [ok11,m11]=verifyMatches('abc778','[0-9]+');"
            " a=[1 2]; [ok12,m12]=verifySameHandle(a,a);"
            " [ok13,m13]=verifyNotSameHandle([1],[1]);"
            " [ok14,m14]=assumeEqual(2,3);"
            " [ok15,m15]=assumeTrue(1<2);"
            " s=[h.NumHandles h.NumTests h.NumFixtures"
            " h.NameLength h.Ran su.NumTests su.NumSources"
            " su.NameLength rn.ModeLength rn.NumPlugins"
            " rp.NumTests rp.PlannedWarmupRuns"
            " rp.MinMeasurements rp.MaxMeasurements"
            " rp.Measured ok1 ok2 ok3 ok4 ok5 ok6 ok7 ok8"
            " ok9 ok10 ok11 ok12 ok13 ok14 ok15"
            " assertTrue(1) assertFalse(0)"
            " assertNotEqual(1,2) fatalAssertEqual(2,2)"
            " fatalAssertTrue(1) length(m1) length(m10)>0];")
        np.testing.assert_allclose(
            val(e),
            [5, 2, 2, 17, 0, 3, 2, 26, 10, 0, 1, 5, 4,
             256, 0] + [1] * 9 + [0, 1, 1, 1, 0, 1]
            + [1] * 5 + [0, 1],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=functiontests('x778'); s=h.NumTests;",
                "h=functiontests({@() 1}); s=h.NumTests;",
                "h=testsuite(42); s=h.NumTests;",
                "h=testrunner('bogus'); s=h.Ran;",
                "h=runperf(); s=h.Measured;",
                "[ok,m]=verifyNotEqual(1); s=ok;",
                "[ok,m]=verifyLessThanOrEqual('a',2); s=ok;",
                "[ok,m]=verifyNumElements([1]); s=ok;",
                "[ok,m]=verifyWarning(42); s=ok;",
                "[ok,m]=verifyThat(3,'IsGreaterThan'); s=ok;",
                "[ok,m]=verifyMatches('a778','['); s=ok;",
                "s=assertTrue(0);",
                "s=fatalAssertEqual(1,2);"):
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

        for seed in (778, 1778, 2778):
            rng = random.Random(seed)
            for case in range(90):
                word = "".join(rng.choice("abcXYZ09")
                               for _ in range(rng.randint(1, 8)))
                word = "w" + word
                proj = "Proj" + word + "Test"
                a = rng.randint(-20, 20)
                b = rng.randint(-20, 20)
                bound = rng.randint(-20, 22)
                floor = rng.randint(-22, 20)
                n_want = rng.choice([2, 3, 4])
                cls = rng.choice(["double", "numeric", "char"])
                wid = f"t{seed}x{case}:w"
                wid2 = rng.choice([wid, wid + "z"])
                warn_free = rng.choice([0, 1])
                thr = rng.randint(-20, 20)
                pattern = rng.choice(
                    ["[0-9]+", "^w", "zzz778"])
                text_val = word + str(rng.randint(0, 99))
                import re as _re
                name_len = len("test" + word) \
                    + len(word + "Test")
                ok = [
                    int(a != b),
                    int(max(a, a + 1) <= bound),
                    int(min(a, a + 1) >= floor),
                    int(3 == n_want),
                    int(cls in ("double", "numeric")),
                    int(wid == wid2),
                    warn_free,
                    int(a < b),
                    int(a > thr),
                    0,
                    int(_re.search(pattern, text_val)
                        is not None),
                    1, 1,
                    int(a == b),
                    int(a < b),
                ]
                free_src = "@() 1" if warn_free else \
                    f"@() warning('{wid}','w')"
                src = (
                    f"h=functiontests({{'test{word}','setup',"
                    f"'{word}Test','helper{word}',"
                    f"'teardown'}});"
                    f" su=testsuite('{proj}',h);"
                    f" rn=testrunner();"
                    f" rp=runperf('{proj}');"
                    f" [ok1,m1]=verifyNotEqual({a},{b});"
                    f" [ok2,m2]=verifyLessThanOrEqual("
                    f"[{a} {a + 1}],{bound});"
                    f" [ok3,m3]=verifyGreaterThanOrEqual("
                    f"[{a} {a + 1}],{floor});"
                    f" [ok4,m4]=verifyNumElements("
                    f"[{a} {b} {a + b}],{n_want});"
                    f" [ok5,m5]=verifyInstanceOf({a},'{cls}');"
                    f" [ok6,m6]=verifyWarning(@() warning("
                    f"'{wid}','w'),'{wid2}');"
                    f" [ok7,m7]=verifyWarningFree({free_src});"
                    f" [ok8,m8]=verifyReturnsTrue("
                    f"@() {a}<{b});"
                    f" [ok9,m9]=verifyThat({a},"
                    f"@(v) v>{thr});"
                    f" [ok10,m10]=verifyFail();"
                    f" [ok11,m11]=verifyMatches('{text_val}',"
                    f"'{pattern}');"
                    f" aa=[{a} {b}];"
                    f" [ok12,m12]=verifySameHandle(aa,aa);"
                    f" [ok13,m13]=verifyNotSameHandle("
                    f"[{a}],[{a}]);"
                    f" [ok14,m14]=assumeEqual({a},{b});"
                    f" [ok15,m15]=assumeTrue({a}<{b});"
                    f" s=[h.NumHandles h.NumTests"
                    f" h.NumFixtures h.NameLength h.Ran"
                    f" h.Simulated su.NumTests su.NumSources"
                    f" su.NameLength su.Ran rn.ModeLength"
                    f" rn.NumPlugins rn.Ran rp.NumTests"
                    f" rp.NumSources rp.NameLength"
                    f" rp.PlannedWarmupRuns rp.MinMeasurements"
                    f" rp.MaxMeasurements rp.Measured rp.Ran"
                    f" ok1 ok2 ok3 ok4 ok5 ok6 ok7 ok8 ok9"
                    f" ok10 ok11 ok12 ok13 ok14 ok15"
                    f" length(m1)>0 length(m6)>0 length(m10)>0"
                    f" length(m14)>0"
                    f" assertTrue(1) assertFalse(0)"
                    f" assertNotEqual({a},{a + 1})"
                    f" fatalAssertEqual({a},{a})"
                    f" fatalAssertTrue(1)];")
                e = env(src)
                check(val(e), [
                    5, 2, 2, name_len, 0, 1,
                    3, 2, len(proj) + name_len, 0,
                    10, 0, 0,
                    1, 1, len(proj), 5, 4, 256, 0, 0,
                    *ok,
                    1 - ok[0], 1 - ok[5], 1, 1 - ok[13],
                    1, 1, 1, 1, 1])
                cases += 1
        print(f"fuzz778 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----



    @unittest.expectedFailure
    def test_d3_real_measurement(self):
        # documented runperf measures execution time;
        # analytic core measures nothing
        e = env("h=runperf('MyTest778'); s=h.Measured;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d4_assume_filters(self):
        # documented assumption failure filters the test
        # and stops its body; here execution continues
        e = env("[ok,m]=assumeEqual(1,2); s=1;")
        self.assertEqual(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d5_constraint_objects(self):
        # documented verifyThat takes a constraint object
        # (matlab.unittest.constraints.*); only a
        # predicate handle is accepted here
        e = env("[ok,m]=verifyThat(3,'IsGreaterThan');"
                " s=ok;")
        self.assertEqual(val(e)[0], 1)



    @unittest.expectedFailure
    def test_d8_dotted_api_absent(self):
        # documented matlab.unittest.TestSuite.fromFile /
        # matlab.perftest.* / matlab.mock.* remain absent
        e = env("s=matlab.unittest.TestSuite.fromFile"
                "('MyTest778.m');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
