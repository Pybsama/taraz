#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 810 Requirements Toolbox (Lane 2).

Requirements Toolbox had zero mentions in PHASES-fa.md
and DOCS-fa.md and was never built.  Thirty-one
documented plain method names of slreq.ReqSet counted
from the official MathWorks class page; twenty-four
were absent and seven (add, children, close, discard,
exportToVersion, find, save) already present; absence
of all twenty-four verified against mr.BUILTINS before
building (total 6438 at the check, moving with
parallel lanes; this file adds exactly 8).  Above the
eight threshold, so later candidates were not assessed.
This step builds the eight core names addAttribute,
addJustification, deleteAttribute, explore,
getImplementationStatus, getVerificationStatus,
importProfile, runTests.  Sixteen more documented
plain names remain absent and unbuilt:
createReferences, getPostLoadFcn, getPreSaveFcn,
importFromDocument, inspectAttribute, profiles,
removeProfile, saveProfileMapping, setPostLoadFcn,
setPreSaveFcn, updateAttribute,
updateImplementationStatus, updateReferences,
updateSrcArtifactUri, updateSrcFileLocation,
updateVerificationStatus.  Contracts from official
MathWorks documentation: addAttribute(rs,name,type)
adds a custom attribute of type Edit, Checkbox,
Combobox or DateTime; addJustification(rs[,...]) adds
a justification; deleteAttribute(rs,name) deletes a
custom attribute; explore(rs) opens the requirement
set in the Requirements Editor;
getImplementationStatus(rs) and
getVerificationStatus(rs) return status summaries;
importProfile(rs,fileName) assigns a profile;
runTests(rs) runs linked test cases.  No dotted name
(slreq.ReqSet, slreq.new) faked.  No real engine: no
real requirement set created or read, no editor
opened, no profile read or assigned, no test run;
Opened/Created/Deleted/Imported/Assigned/Queried/
TestsRun/NumPass/NumFail/Total/Implemented/Verified/
Justified/NoneCount are always 0 and no success is
faked.  A real in-memory state/registry core: adds
and profile assignment really store in this process's
registry (Stored 1; NumSettings, NumAttributes and
NumJustifications count that set), deleteAttribute
really removes from that registry (RegistryRemoved),
and readers read that registry (HasReqSet),
Simulated 1.  Seeded fuzz (three seeds) compares
against the independent closed-form reference below.
Deviations D1-D8 in fuzz810-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("addAttribute addJustification "
         "deleteAttribute explore "
         "getImplementationStatus "
         "getVerificationStatus importProfile "
         "runTests").split()
REJECTED = ("addAttributes addJustifications "
            "deleteAttributes explores "
            "getImplementationStatuses "
            "getVerificationStatuses importProfiles "
            "runTest addAttribut addJustificatio "
            "deleteAttribut getImplementationStatu "
            "getVerificationStatu importProfil "
            "AddAttribute AddJustification "
            "DeleteAttribute Explore RunTests "
            "IMPORTPROFILE").split()
TYPES = {"Edit": 1, "Checkbox": 2,
         "Combobox": 3, "DateTime": 4}


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def parts(path):
    return path.rsplit("/", 1)[-1], path.count("/")


def csum(s):
    return sum(ord(c) for c in s)


class TestFuzz810(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 8)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 20)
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
            "a=addAttribute('rsdoc810','attr810',"
            "'Combobox','Description','desc810');"
            " j=addJustification('rsdoc810','Summary',"
            "'sum810');"
            " p=importProfile('rsdoc810',"
            "'dir810/prof810.xml');"
            " gi=getImplementationStatus('rsdoc810');"
            " gv=getVerificationStatus('rsdoc810');"
            " x=explore('rsdoc810');"
            " r=runTests('rsdoc810');"
            " d=deleteAttribute('rsdoc810','attr810');"
            " s=[a.NumArgs a.RsLength a.NameLength"
            " a.TypeLength a.TypeCode a.NumOptions"
            " a.Checksum a.Stored a.NumSettings"
            " a.NumAttributes a.NumJustifications"
            " a.Created"
            " j.NumArgs j.RsLength j.NumOptions"
            " j.SummaryLength j.Checksum j.Stored"
            " j.NumSettings j.NumAttributes"
            " j.NumJustifications j.Created"
            " p.NumArgs p.RsLength p.ValueLength"
            " p.PathDepth p.LeafLength p.Checksum"
            " p.Stored p.NumSettings p.NumAttributes"
            " p.NumJustifications p.Imported p.Assigned"
            " gi.NumArgs gi.RsLength gi.HasReqSet"
            " gi.NumSettings gi.NumAttributes"
            " gi.NumJustifications gi.Checksum gi.Total"
            " gi.Implemented gi.Justified gi.NoneCount"
            " gi.Queried"
            " gv.NumArgs gv.RsLength gv.HasReqSet"
            " gv.NumSettings gv.NumAttributes"
            " gv.NumJustifications gv.Checksum gv.Total"
            " gv.Verified gv.Justified gv.NoneCount"
            " gv.Queried"
            " x.NumArgs x.RsLength x.HasReqSet"
            " x.NumSettings x.NumAttributes"
            " x.NumJustifications x.Checksum x.Opened"
            " r.NumArgs r.RsLength r.NumOptions"
            " r.HasReqSet r.NumSettings r.NumAttributes"
            " r.NumJustifications r.Checksum r.TestsRun"
            " r.NumPass r.NumFail"
            " d.NumArgs d.RsLength d.NameLength"
            " d.Checksum d.RegistryRemoved d.NumSettings"
            " d.NumAttributes d.NumJustifications"
            " d.Deleted];")
        np.testing.assert_allclose(
            val(e),
            [5, 8, 7, 8, 3, 1, 2113, 1, 1, 1, 0, 0,
             3, 8, 1, 6, 1186, 1, 2, 1, 1, 0,
             2, 8, 18, 1, 11, 2186, 1, 3, 1, 1, 0, 0,
             1, 8, 1, 3, 1, 1, 692, 0, 0, 0, 0, 0,
             1, 8, 1, 3, 1, 1, 692, 0, 0, 0, 0, 0,
             1, 8, 1, 3, 1, 1, 692, 0,
             1, 8, 0, 1, 3, 1, 1, 692, 0, 0, 0,
             2, 8, 7, 1288, 1, 2, 0, 1, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=addAttribute('rs810','a810');"
                " s=h.Stored;",
                "h=addAttribute('rs810','a810','Bogus');"
                " s=h.Stored;",
                "h=addAttribute(42,'a810','Edit');"
                " s=h.Stored;",
                "h=addAttribute('rs810','','Edit');"
                " s=h.Stored;",
                "h=addJustification(); s=h.Stored;",
                "h=addJustification('rs810','Summary');"
                " s=h.Stored;",
                "h=deleteAttribute('rs810');"
                " s=h.Deleted;",
                "h=deleteAttribute('rs810',42);"
                " s=h.Deleted;",
                "h=explore(); s=h.Opened;",
                "h=explore(42); s=h.Opened;",
                "h=getImplementationStatus();"
                " s=h.Queried;",
                "h=getVerificationStatus('a810','b810');"
                " s=h.Queried;",
                "h=importProfile('rs810','');"
                " s=h.Stored;",
                "h=importProfile('rs810',42);"
                " s=h.Stored;",
                "h=runTests(); s=h.TestsRun;",
                "h=runTests('rs810','Opt810');"
                " s=h.TestsRun;"):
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

        for seed in (810, 1810, 2810):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                rs = f"rs{seed}_{case}_{word}"
                attr = "attr" + word
                typ = rng.choice(list(TYPES))
                has_desc = rng.random() < 0.5
                desc = "desc" + word
                has_sum = rng.random() < 0.5
                summary = "sum" + word
                eff_sum = summary if has_sum else ""
                prefix = rng.choice(
                    ["", "dir810/", "a/b810/"])
                prof = prefix + "prof" + word + ".xml"
                pleaf, pdepth = parts(prof)
                # independent closed-form reference;
                # fresh rs per case: settings run
                # attr=1, +justification=2, +profile=3,
                # delete attr leaves 2
                want = [
                    # addAttribute(rs,attr,typ[,desc])
                    3 + 2 * bool(has_desc), len(rs),
                    len(attr), len(typ), TYPES[typ],
                    bool(has_desc),
                    csum(rs + attr + typ),
                    1, 1, 1, 0, 0, 1,
                    # addJustification(rs[,summary])
                    1 + 2 * bool(has_sum), len(rs),
                    bool(has_sum), len(eff_sum),
                    csum(rs + eff_sum),
                    1, 2, 1, 1, 0, 1,
                    # importProfile(rs,prof)
                    2, len(rs), len(prof), pdepth,
                    len(pleaf), csum(rs + prof),
                    1, 3, 1, 1, 0, 0, 1,
                    # getImplementationStatus(rs)
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 0, 0, 1,
                    # getVerificationStatus(rs)
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 0, 0, 1,
                    # explore(rs)
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 1,
                    # runTests(rs)
                    1, len(rs), 0, 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 1,
                    # deleteAttribute(rs,attr)
                    2, len(rs), len(attr),
                    csum(rs + attr), 1, 2, 0, 1, 0, 1,
                ]
                desc_src = (
                    f",'Description','{desc}'"
                    if has_desc else "")
                sum_src = (
                    f",'Summary','{summary}'"
                    if has_sum else "")
                src_code = (
                    f"a=addAttribute('{rs}','{attr}',"
                    f"'{typ}'{desc_src});"
                    f" j=addJustification('{rs}'{sum_src});"
                    f" p=importProfile('{rs}','{prof}');"
                    " gi=getImplementationStatus"
                    f"('{rs}');"
                    " gv=getVerificationStatus"
                    f"('{rs}');"
                    f" x=explore('{rs}');"
                    f" r=runTests('{rs}');"
                    f" d=deleteAttribute('{rs}','{attr}');"
                    " s=[a.NumArgs a.RsLength a.NameLength"
                    " a.TypeLength a.TypeCode a.NumOptions"
                    " a.Checksum a.Stored a.NumSettings"
                    " a.NumAttributes a.NumJustifications"
                    " a.Created a.Simulated"
                    " j.NumArgs j.RsLength j.NumOptions"
                    " j.SummaryLength j.Checksum j.Stored"
                    " j.NumSettings j.NumAttributes"
                    " j.NumJustifications j.Created"
                    " j.Simulated"
                    " p.NumArgs p.RsLength p.ValueLength"
                    " p.PathDepth p.LeafLength p.Checksum"
                    " p.Stored p.NumSettings"
                    " p.NumAttributes p.NumJustifications"
                    " p.Imported p.Assigned p.Simulated"
                    " gi.NumArgs gi.RsLength gi.HasReqSet"
                    " gi.NumSettings gi.NumAttributes"
                    " gi.NumJustifications gi.Checksum"
                    " gi.Total gi.Implemented gi.Justified"
                    " gi.NoneCount gi.Queried gi.Simulated"
                    " gv.NumArgs gv.RsLength gv.HasReqSet"
                    " gv.NumSettings gv.NumAttributes"
                    " gv.NumJustifications gv.Checksum"
                    " gv.Total gv.Verified gv.Justified"
                    " gv.NoneCount gv.Queried gv.Simulated"
                    " x.NumArgs x.RsLength x.HasReqSet"
                    " x.NumSettings x.NumAttributes"
                    " x.NumJustifications x.Checksum"
                    " x.Opened x.Simulated"
                    " r.NumArgs r.RsLength r.NumOptions"
                    " r.HasReqSet r.NumSettings"
                    " r.NumAttributes r.NumJustifications"
                    " r.Checksum r.TestsRun r.NumPass"
                    " r.NumFail r.Simulated"
                    " d.NumArgs d.RsLength d.NameLength"
                    " d.Checksum d.RegistryRemoved"
                    " d.NumSettings d.NumAttributes"
                    " d.NumJustifications d.Deleted"
                    " d.Simulated];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz810 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented status summaries count real
        # requirements; registry core returns Total 0
        e = env("h=getImplementationStatus('rs810');"
                " s=h.Total;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d2_explore_open(self):
        # documented explore opens Requirements
        # Editor; Opened is 0
        e = env("h=explore('rs810'); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_add_attribute(self):
        # documented addAttribute creates a real
        # custom attribute; Created is 0
        e = env("h=addAttribute('rs810','a810','Edit');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_add_justification(self):
        # documented addJustification creates a real
        # justification; Created is 0
        e = env("h=addJustification('rs810');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_delete_attribute(self):
        # documented deleteAttribute deletes from the
        # real set; Deleted is 0
        e = env("h=deleteAttribute('rs810','a810');"
                " s=h.Deleted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_status_counts(self):
        # documented statuses report implemented /
        # verified counts; both are 0
        e = env("h=getVerificationStatus('rs810');"
                " s=h.Verified;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_d7_profile_and_tests(self):
        # documented importProfile assigns a profile
        # and runTests runs tests; Assigned/TestsRun
        # are 0
        e = env("h=runTests('rs810'); s=h.TestsRun;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_names(self):
        # documented createReferences etc. remain
        # unbuilt and no real set is queried; Queried
        # is 0
        e = env("h=getImplementationStatus('rs810');"
                " s=h.Queried;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
