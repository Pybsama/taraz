#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 781 MATLAB Unit Testing compatibility
(Lane 1).

Addresses D1-D8 of fuzz778-fa.md in ext_compat781.py:
41 documented new names (localfunctions plus the 40
assume/assert/fatalAssert counterparts of the thirteen
step-778 verify bases and False that were absent;
absence of all 41 verified against mr.BUILTINS before
building, total 6301 at the check, moving with parallel
lanes) and 24 overrides (every step-778 name).  The
step-778 fuzz basket is preserved exactly (270 cases,
12150 elements, 0 mismatches on re-run); only real
measurable behaviour and honest fields were added:
qualifications accept a leading struct testCase and
record Passed/Failed/Incomplete on it and in the
session (assume failure is Incomplete, not Failed),
functiontests/testsuite carry Name cells and honest
Discovered/Executed 0 (testsuite also counts real
on-disk sources), runperf carries MeasuredSeconds /
ActualWarmupRuns / ActualMeasurements 0 beside the real
perf_counter clock resolution, verifyThat accepts text
or struct constraints with an explicit bound (the
bound-less text form still errors), localfunctions
returns handles to the session's registered user
functions so functiontests(localfunctions) works,
trailing diagnostic text is accepted and appended to
failure messages, and testrunner counts given plugins
with PluginExecuted 0.  4 pins removed from
test_fuzz778 (D1 testCase recording, D2 Name cell, D6
localfunctions, D7 diagnostic argument), 4 remain there
(D3, D4, D5, D8); the remainders (real TestCase object,
real Test array, real measurement, assume filtering,
constraint objects, file-scope localfunctions, plugin
execution, dotted matlab.unittest.* API) are pinned
expectedFailure below, never claimed closed.  Ran and
Measured stay 0 and no success is faked.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("localfunctions "
       "assumeNotEqual assumeLessThanOrEqual "
       "assumeGreaterThanOrEqual assumeNumElements "
       "assumeInstanceOf assumeWarning "
       "assumeWarningFree assumeReturnsTrue assumeThat "
       "assumeFail assumeMatches assumeSameHandle "
       "assumeNotSameHandle assumeFalse "
       "assertLessThanOrEqual assertGreaterThanOrEqual "
       "assertNumElements assertInstanceOf assertWarning "
       "assertWarningFree assertReturnsTrue assertThat "
       "assertFail assertMatches assertSameHandle "
       "assertNotSameHandle "
       "fatalAssertNotEqual fatalAssertLessThanOrEqual "
       "fatalAssertGreaterThanOrEqual "
       "fatalAssertNumElements fatalAssertInstanceOf "
       "fatalAssertWarning fatalAssertWarningFree "
       "fatalAssertReturnsTrue fatalAssertThat "
       "fatalAssertFail fatalAssertMatches "
       "fatalAssertSameHandle fatalAssertNotSameHandle "
       "fatalAssertFalse").split()
OVERRIDES = ("functiontests testsuite testrunner runperf "
             "verifyNotEqual verifyLessThanOrEqual "
             "verifyGreaterThanOrEqual verifyNumElements "
             "verifyInstanceOf verifyWarning "
             "verifyWarningFree verifyReturnsTrue "
             "verifyThat verifyFail verifyMatches "
             "verifySameHandle verifyNotSameHandle "
             "assertTrue assertFalse assertNotEqual "
             "assumeEqual assumeTrue fatalAssertEqual "
             "fatalAssertTrue").split()
REJECTED = ("localFunctions LocalFunctions "
            "assumeNotequal assertSamehandle "
            "fatalAssertFALSE assumeWarningfree").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


class TestCompat781(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 41)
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

    def test_d1_testcase_recording(self):
        e = env(
            "tc=struct('x',1);"
            " [ok1,m1]=verifyNotEqual(tc,1,1);"
            " [ok2,m2]=verifyNotEqual(tc,1,2);"
            " [ok3,m3]=assumeEqual(tc,1,2);"
            " s=[ok1 ok2 ok3 tc.NumQualifications"
            " tc.Passed tc.Failed tc.Incomplete tc.LastOk"
            " strcmp(tc.LastKind,'assume')];")
        np.testing.assert_allclose(
            val(e), [0, 1, 0, 3, 1, 1, 1, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d2_name_cells(self):
        e = env(
            "h=functiontests({'testOne781','setup',"
            "'twoTest','teardownOnce'});"
            " su=testsuite('MyTest781',h);"
            " s=[length(h.Name) length(h.TestNames)"
            " length(h.FixtureNames) h.SetupCount"
            " h.TeardownCount h.Discovered h.Executed h.Ran"
            " length(su.Name) su.NumExistingSources"
            " su.AllSourcesExist su.Discovered su.Ran];")
        np.testing.assert_allclose(
            val(e), [2, 2, 2, 1, 1, 0, 0, 0, 3, 0, 0, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d3_honest_runperf_fields(self):
        e = env(
            "rp=runperf('MyTest781');"
            " s=[rp.Measured rp.MeasuredSeconds"
            " rp.ActualWarmupRuns rp.ActualMeasurements"
            " rp.ClockResolutionSeconds>0"
            " strcmp(rp.TimingMethod,'none') rp.Ran"
            " rp.PlannedWarmupRuns rp.MinMeasurements"
            " rp.MaxMeasurements];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 0, 1, 1, 0, 5, 4, 256],
            rtol=1e-12, atol=1e-12)

    def test_d4_session_recording(self):
        e = env(
            "r0=testrunner();"
            " [ok1,m1]=assumeEqual(1,2);"
            " [ok2,m2]=verifyFail('x781');"
            " try fatalAssertTrue(0); catch; end;"
            " r1=testrunner();"
            " s=[ok1 ok2"
            " r1.NumQualifications-r0.NumQualifications"
            " r1.NumIncomplete-r0.NumIncomplete"
            " r1.NumFailed-r0.NumFailed"
            " r1.FatalAssertTrips-r0.FatalAssertTrips"
            " r1.Ran];")
        np.testing.assert_allclose(
            val(e), [0, 0, 3, 1, 2, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d5_constraint_forms(self):
        e = env(
            "[ok1,m1]=verifyThat(3,'IsGreaterThan',2);"
            " [ok2,m2]=verifyThat(3,'IsLessThan',2);"
            " c=struct('Constraint','IsEqualTo','Bound',3);"
            " [ok3,m3]=verifyThat(3,c);"
            " [ok4,m4]=assumeThat(1,'IsTrue');"
            " [ok5,m5]=verifyThat([],'IsEmpty');"
            " [ok6,m6]=verifyThat(3,'IsOfClass','double');"
            " s=[ok1 ok2 ok3 ok4 ok5 ok6"
            " assertThat(5,'IsGreaterThan',4)];")
        np.testing.assert_allclose(
            val(e), [1, 0, 1, 1, 1, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d6_localfunctions_workflow(self):
        e = env(
            "function y=testOne781(x)\ny=x+1;\nend\n"
            "function setup()\nend\n"
            "function y=helper781(x)\ny=x;\nend\n"
            "c=localfunctions();"
            " h=functiontests(localfunctions);"
            " s=[length(c) h.NumHandles h.NumTests"
            " h.NumFixtures length(h.Name) h.Ran];")
        np.testing.assert_allclose(
            val(e), [3, 3, 1, 1, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d7_diagnostic_and_plugins(self):
        e = env(
            "[ok1,m1]=verifyWarning(@() warning('t781:x',"
            "'w'),'t781:x','diag781');"
            " [ok2,m2]=verifyNotEqual(1,1,'diag781');"
            " rn=testrunner('textoutput','plugA781',"
            "struct('Name','plugB781'));"
            " s=[ok1 ok2 length(m2)>7 rn.NumPlugins"
            " length(rn.PluginNames) rn.PluginExecuted"
            " rn.Ran rn.ModeLength];")
        np.testing.assert_allclose(
            val(e), [1, 0, 1, 2, 2, 0, 0, 10],
            rtol=1e-12, atol=1e-12)

    def test_d8_counterparts(self):
        e = env(
            "[ok1,m1]=assumeNotEqual(1,2);"
            " [ok2,m2]=assumeFalse(1>2);"
            " [ok3,m3]=assumeFail();"
            " s=[ok1 ok2 ok3"
            " assertLessThanOrEqual([1 2],2)"
            " assertNumElements([1 2;3 4],4)"
            " assertMatches('abc781','[0-9]+')"
            " fatalAssertGreaterThanOrEqual([2 3],2)"
            " fatalAssertFalse(1>2)"
            " fatalAssertInstanceOf(3,'numeric')];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 1, 1, 1, 1, 1, 1],
            rtol=1e-12, atol=1e-12)
        for src in ("s=assertFail();",
                    "s=fatalAssertNotEqual(1,1);",
                    "s=assertWarningFree(@() warning("
                    "'t781:y','w'));"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_documented_errors(self):
        for src in (
                "c=localfunctions(1); s=length(c);",
                "[ok,m]=verifyThat(3,'IsGreaterThan'); s=ok;",
                "[ok,m]=verifyThat(3,'Bogus781',1); s=ok;",
                "[ok,m]=assumeNotEqual(1); s=ok;",
                "s=assertNumElements([1],2);",
                "h=testrunner('bogus'); s=h.Ran;",
                "[ok,m]=verifyMatches('a781','['); s=ok;",
                "s=fatalAssertFalse(1);"):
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

        for seed in (781, 1781, 2781):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                proj = "Proj" + word + "Test"
                a = rng.randint(-20, 20)
                b = rng.randint(-20, 20)
                thr = rng.randint(-20, 20)
                n_plugins = rng.randint(0, 3)
                plugins = "".join(
                    f",'plug{word}{i}'"
                    for i in range(n_plugins))
                diag = "d" + word
                name_len = len("test" + word) \
                    + len(word + "Test")
                ok = [
                    int(a != b),        # assumeNotEqual
                    int(not a > b),     # assumeFalse
                    int(a > thr),       # assumeThat
                    int(a != b),        # verifyNotEqual tc
                    int(a > thr),       # verifyThat constr.
                ]
                src = (
                    f"h=functiontests({{'test{word}','setup',"
                    f"'{word}Test','helper{word}',"
                    f"'teardown'}});"
                    f" su=testsuite('{proj}',h);"
                    f" rn=testrunner('textoutput'{plugins});"
                    f" rp=runperf('{proj}');"
                    f" tc=struct('x',1);"
                    f" [ok1,m1]=assumeNotEqual({a},{b});"
                    f" [ok2,m2]=assumeFalse({a}>{b});"
                    f" [ok3,m3]=assumeThat({a},@(v) v>{thr});"
                    f" [ok4,m4]=verifyNotEqual(tc,{a},{b},"
                    f"'{diag}');"
                    f" [ok5,m5]=verifyThat({a},"
                    f"'IsGreaterThan',{thr});"
                    f" s=[h.NumTests h.NumFixtures"
                    f" length(h.Name) length(h.FixtureNames)"
                    f" h.SetupCount h.TeardownCount"
                    f" h.Discovered h.Ran"
                    f" su.NumTests length(su.Name)"
                    f" su.NumExistingSources su.Ran"
                    f" rn.NumPlugins rn.PluginExecuted rn.Ran"
                    f" rp.Measured rp.ActualMeasurements"
                    f" rp.ClockResolutionSeconds>0"
                    f" length(localfunctions())"
                    f" ok1 ok2 ok3 ok4 ok5"
                    f" tc.NumQualifications tc.Passed"
                    f" tc.Failed tc.Incomplete"
                    f" length(m4)>0"
                    f" assertLessThanOrEqual({a},"
                    f"{a + abs(b)})"
                    f" assertNumElements([{a} {b}],2)"
                    f" fatalAssertGreaterThanOrEqual("
                    f"[{a} {a + 1}],{a})"
                    f" fatalAssertFalse({a}>{a + 1})"
                    f" assertWarningFree(@() 1)];")
                e = env(src)
                check(val(e), [
                    2, 2, 2, 2, 1, 1, 0, 0,
                    3, 3, 0, 0,
                    n_plugins, 0, 0,
                    0, 0, 1,
                    0,
                    *ok,
                    1, ok[3], 1 - ok[3], 0,
                    1 - ok[3],
                    1, 1, 1, 1, 1])
                cases += 1
        print(f"fuzz781 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_real_testcase_object(self):
        # documented qualifications record on a real
        # matlab.unittest.TestCase object; here a struct
        # testCase only (D1)
        e = env("tc=struct('x',1);"
                " [ok,m]=verifyNotEqual(tc,1,1);"
                " s=strcmp(class(tc),"
                "'matlab.unittest.TestCase');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_real_test_array(self):
        # documented functiontests returns a Test array;
        # here an analytic struct with a Name cell (D2)
        e = env("h=functiontests({'testOne781'});"
                " s=strcmp(class(h),'matlab.unittest.Test');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_real_measurement(self):
        # documented runperf measures execution time;
        # analytic core measures nothing (D3)
        e = env("h=runperf('MyTest781'); s=h.Measured;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_assume_filters(self):
        # documented assumption failure filters the test
        # and stops its body; here execution continues
        # and only the Incomplete count moves (D4)
        e = env("[ok,m]=assumeEqual(1,2); s=1;")
        self.assertEqual(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_constraint_objects(self):
        # documented verifyThat takes a constraint object
        # (matlab.unittest.constraints.*); text/struct
        # forms only here (D5)
        e = env("[ok,m]=verifyThat(3,"
                "matlab.unittest.constraints.IsGreaterThan"
                "(2)); s=ok;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_file_scope_localfunctions(self):
        # documented localfunctions returns the current
        # file's local functions for discovery; with no
        # file loaded nothing is discovered (D6)
        e = env("h=functiontests(localfunctions);"
                " s=h.NumTests;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_plugin_execution(self):
        # documented runner plugins execute during a run;
        # here they are only counted (D7)
        e = env("rn=testrunner('textoutput','plug781');"
                " s=rn.PluginExecuted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_dotted_api(self):
        # documented matlab.unittest.TestSuite.fromFile /
        # matlab.perftest.* / matlab.mock.* remain absent
        # (D8)
        e = env("s=matlab.unittest.TestSuite.fromFile"
                "('MyTest781.m');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
