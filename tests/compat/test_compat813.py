#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 813 Requirements Toolbox compat
(Lane 1).

D1-D8 from fuzz810-fa.md, half-closed honestly in
ext_compat813.py: 8 new documented MathWorks plain
names (from the sixteen unbuilt documented names
catalogued in step 810; absence of all sixteen verified
against mr.BUILTINS before building) createReferences,
inspectAttribute, profiles, removeProfile,
saveProfileMapping, updateAttribute,
updateImplementationStatus, updateVerificationStatus,
plus 8 overrides of the step-810 names; this file adds
exactly 8 names.  Eight documented names stay in the
labelled remainder, unbuilt: getPostLoadFcn,
getPreSaveFcn, importFromDocument, setPostLoadFcn,
setPreSaveFcn, updateReferences, updateSrcArtifactUri,
updateSrcFileLocation.  The step-810 fuzz basket is
preserved exactly and only real measurable behaviour
and honest fields were added.  No success is faked:
Opened/Created/Deleted/Imported/Assigned/Queried/
TestsRun/NumPass/NumFail/Total/Implemented/Verified/
Justified/NoneCount/Updated/Saved/Removed/Inspected/
NumReferences are always 0, no requirement set is
created or read, no editor is opened, no profile is
read, assigned or saved and no test is run.  The
setters really store in this process's compat registry
(Stored 1) and readers/removers read and shrink it
(HasCompatReqSet, NumCompatSettings, TotalNumSettings,
CompatRemoved, RegistryRemoved).
D1 half: Message plus real texts and on-disk
existence; single outputs stay registry structs
(pinned).  D2 half: real set name and compat-registry
read; no editor opened (pinned).  D3 half: real
attribute name/type/description texts and compat store;
nothing created (pinned).  D4 half: real Summary text
and compat store; nothing created (pinned).  D5 half:
real attribute name and compat removal; nothing
deleted from a real set (pinned).  D6 half: real set
name and compat-registry read; no status measured
(pinned).  D7 half: real profile file text and on-disk
existence plus compat store/read; no profile assigned,
no test run (pinned).  D8 half: eight plain documented
names built and storing/reading/shrinking the compat
registry, eight documented names still absent; nothing
created, updated or saved (pinned).
Labelled guesses are in the ext_compat813.py docstring.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("createReferences inspectAttribute profiles "
       "removeProfile saveProfileMapping "
       "updateAttribute updateImplementationStatus "
       "updateVerificationStatus").split()
OVERRIDES = ("addAttribute addJustification "
             "deleteAttribute explore "
             "getImplementationStatus "
             "getVerificationStatus importProfile "
             "runTests").split()
REMAINING = ("getPostLoadFcn getPreSaveFcn "
             "importFromDocument setPostLoadFcn "
             "setPreSaveFcn updateReferences "
             "updateSrcArtifactUri "
             "updateSrcFileLocation").split()
REJECTED = ("createReference inspectAttribut "
            "profiless removeProfiles "
            "saveProfileMappings updateAttributes "
            "updateImplementationStatu "
            "updateVerificationStatu CreateReferences "
            "Profiles RemoveProfile "
            "UpdateAttribute").split()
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


class TestCompat813(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 8)
        self.assertEqual(len(OVERRIDES), 8)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_d1_message_and_texts(self):
        e = env(
            "a=addAttribute('rs813d1','attr813',"
            "'Combobox','Description','desc813');"
            " x=explore('rs813d1');"
            " s=[length(a.Message)>0 a.Created"
            " length(a.AttrName) length(a.AttrType)"
            " length(a.Description) a.HasCompatReqSet"
            " a.NumCompatSettings a.TotalNumSettings"
            " length(x.RsName) x.Opened"
            " x.NumCompatSettings x.TotalNumSettings];")
        np.testing.assert_allclose(
            val(e), [1, 0, 7, 8, 7, 1, 1, 2,
                     7, 0, 1, 2],
            rtol=1e-12, atol=1e-12)

    def test_d2_explore_fields(self):
        e = env(
            "x=explore('rs813d2none');"
            " s=[x.NumArgs x.RsLength x.HasReqSet"
            " x.NumSettings x.NumAttributes"
            " x.NumJustifications x.Opened"
            " length(x.RsName) x.HasCompatReqSet"
            " x.NumCompatSettings x.TotalNumSettings"
            " length(x.Message)>0];")
        np.testing.assert_allclose(
            val(e), [1, 11, 0, 0, 0, 0, 0,
                     11, 0, 0, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d3_add_attribute_fields(self):
        e = env(
            "a=addAttribute('rs813d3','a813','Edit',"
            "'Description','d813desc');"
            " ia=inspectAttribute('rs813d3','a813');"
            " s=[a.Stored a.NumSettings a.Created"
            " length(a.AttrName) length(a.AttrType)"
            " length(a.Description)"
            " a.NumCompatSettings a.TotalNumSettings"
            " ia.HasAttribute length(ia.AttrType)"
            " ia.Inspected ia.NumCompatSettings];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 0, 4, 4, 8, 1, 2, 1, 4, 0, 1],
            rtol=1e-12, atol=1e-12)

    def test_d4_add_justification_fields(self):
        e = env(
            "j=addJustification('rs813d4','Summary',"
            "'sum813');"
            " s=[j.NumArgs j.SummaryLength j.Stored"
            " j.NumSettings j.NumJustifications"
            " j.Created length(j.Summary)"
            " j.HasCompatReqSet j.NumCompatSettings"
            " j.TotalNumSettings];")
        np.testing.assert_allclose(
            val(e), [3, 6, 1, 1, 1, 0, 6, 1, 1, 2],
            rtol=1e-12, atol=1e-12)

    def test_d5_delete_attribute_fields(self):
        e = env(
            "a=addAttribute('rs813d5','a813',"
            "'Checkbox');"
            " d=deleteAttribute('rs813d5','a813');"
            " s=[d.RegistryRemoved d.CompatRemoved"
            " d.Deleted d.NumSettings d.NumAttributes"
            " length(d.AttrName) d.HasCompatReqSet"
            " d.NumCompatSettings d.TotalNumSettings];")
        np.testing.assert_allclose(
            val(e), [1, 1, 0, 0, 0, 4, 1, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d6_status_fields(self):
        e = env(
            "gi=getImplementationStatus('rs813d6none');"
            " gv=getVerificationStatus('rs813d6none');"
            " s=[gi.HasReqSet gi.NumSettings gi.Total"
            " gi.Implemented gi.Justified gi.NoneCount"
            " gi.Queried length(gi.RsName)"
            " gi.HasCompatReqSet gi.NumCompatSettings"
            " gi.TotalNumSettings gv.Total gv.Verified"
            " gv.Queried gv.NumCompatSettings];")
        np.testing.assert_allclose(
            val(e),
            [0, 0, 0, 0, 0, 0, 0, 11, 0, 0, 0,
             0, 0, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d7_profile_and_tests_fields(self):
        e = env(
            "p=importProfile('rs813d7',"
            "'dir813none/prof813.xml');"
            " r=runTests('rs813d7');"
            " s=[p.ValueLength p.PathDepth"
            " p.LeafLength p.Stored p.Imported"
            " p.Assigned length(p.ProfileFile)"
            " p.ProfileFileExists p.NumCompatSettings"
            " p.TotalNumSettings r.HasReqSet"
            " r.NumSettings r.TestsRun r.NumPass"
            " r.NumFail length(r.RsName)"
            " r.NumCompatSettings r.TotalNumSettings];")
        np.testing.assert_allclose(
            val(e),
            [22, 1, 11, 1, 0, 0, 22, 0, 1, 2,
             1, 1, 0, 0, 0, 7, 1, 2],
            rtol=1e-12, atol=1e-12)

    def test_d8_plain_names_work(self):
        self.assertEqual(len(REMAINING), 8)
        for n in REMAINING:
            self.assertNotIn(n, mr.BUILTINS)
        e = env(
            "ua=updateAttribute('rs813d8','a813',"
            "'DateTime');"
            " ia=inspectAttribute('rs813d8','a813');"
            " p=importProfile('rs813d8','prof813.xml');"
            " pr=profiles('rs813d8');"
            " sm=saveProfileMapping('rs813d8',"
            "'map813.xml');"
            " ui=updateImplementationStatus('rs813d8');"
            " uv=updateVerificationStatus('rs813d8');"
            " cr=createReferences('rs813d8');"
            " rp=removeProfile('rs813d8');"
            " s=[ua.Stored ua.NumCompatSettings"
            " ua.Updated ua.TypeCode ia.HasAttribute"
            " length(ia.AttrType) ia.Inspected"
            " p.NumCompatSettings pr.NumProfiles"
            " length(pr.ProfileFile)"
            " pr.NumCompatSettings pr.Queried"
            " sm.Stored sm.NumCompatSettings sm.Saved"
            " sm.MappingFileExists"
            " ui.NumCompatSettings ui.Updated ui.Total"
            " ui.Implemented uv.Verified uv.Updated"
            " cr.NumCompatSettings cr.NumReferences"
            " cr.Created cr.Queried"
            " rp.RegistryRemoved rp.NumCompatSettings"
            " rp.Removed];")
        np.testing.assert_allclose(
            val(e),
            [1, 1, 0, 4, 1, 8, 0, 2, 1, 11, 2, 0,
             1, 3, 0, 0, 3, 0, 0, 0, 0, 0,
             3, 0, 0, 0, 1, 2, 0],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "h=createReferences(); s=h.Created;",
                "h=createReferences('a813','b813');"
                " s=h.Created;",
                "h=createReferences(42); s=h.Created;",
                "h=inspectAttribute('rs813');"
                " s=h.HasAttribute;",
                "h=inspectAttribute('rs813',42);"
                " s=h.HasAttribute;",
                "h=profiles(); s=h.NumProfiles;",
                "h=removeProfile('a813','b813');"
                " s=h.Removed;",
                "h=saveProfileMapping('rs813','');"
                " s=h.Stored;",
                "h=saveProfileMapping('rs813',42);"
                " s=h.Stored;",
                "h=updateAttribute('rs813','a813');"
                " s=h.Stored;",
                "h=updateAttribute('rs813','a813',"
                "'Bogus'); s=h.Stored;",
                "h=updateImplementationStatus();"
                " s=h.Updated;",
                "h=updateVerificationStatus('a813',"
                "'b813'); s=h.Updated;",
                "h=explore(); s=h.Opened;",
                "h=addAttribute('rs813','a813',"
                "'Bogus'); s=h.Stored;",
                "h=runTests('rs813','Opt813');"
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

        for seed in (813, 1813, 2813):
            rng = random.Random(seed)
            for case in range(60):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                rs = f"rs{seed}_{case}_{word}"
                attr = "attr" + word
                typ = rng.choice(list(TYPES))
                has_desc = rng.random() < 0.5
                desc = "desc" + word
                eff_desc = desc if has_desc else ""
                has_sum = rng.random() < 0.5
                summary = "sum" + word
                eff_sum = summary if has_sum else ""
                prefix = rng.choice(
                    ["", "dir813none/", "a/b813none/"])
                prof = prefix + "prof" + word + ".xml"
                pleaf, pdepth = parts(prof)
                mapping = prefix + "map" + word + ".xml"
                mleaf, mdepth = parts(mapping)
                # independent closed-form reference;
                # fresh rs per case: original registry
                # settings run attr=1, +justification=2,
                # +profile=3, delete attr leaves 2; the
                # compat registry mirrors that, then
                # updateAttribute re-adds the attribute
                # (3), saveProfileMapping adds the
                # mapping (4), removeProfile leaves 3
                want = [
                    # addAttribute override
                    3 + 2 * bool(has_desc), len(rs),
                    len(attr), len(typ), TYPES[typ],
                    bool(has_desc),
                    csum(rs + attr + typ),
                    1, 1, 1, 0, 0, 1,
                    len(attr), len(typ), len(eff_desc),
                    1, 1, 2, 1,
                    # addJustification override
                    1 + 2 * bool(has_sum), len(rs),
                    bool(has_sum), len(eff_sum),
                    csum(rs + eff_sum),
                    1, 2, 1, 1, 0, 1,
                    len(eff_sum), 1, 2, 4, 1,
                    # importProfile override
                    2, len(rs), len(prof), pdepth,
                    len(pleaf), csum(rs + prof),
                    1, 3, 1, 1, 0, 0, 1,
                    len(prof), 0, 1, 3, 6, 1,
                    # getImplementationStatus override
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 0, 0, 1,
                    len(rs), 1, 3, 6, 1,
                    # getVerificationStatus override
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 0, 0, 1,
                    len(rs), 1, 3, 6, 1,
                    # explore override
                    1, len(rs), 1, 3, 1, 1, csum(rs),
                    0, 1, len(rs), 1, 3, 6, 1,
                    # runTests override
                    1, len(rs), 0, 1, 3, 1, 1, csum(rs),
                    0, 0, 0, 1, len(rs), 1, 3, 6, 1,
                    # deleteAttribute override
                    2, len(rs), len(attr),
                    csum(rs + attr), 1, 2, 0, 1, 0, 1,
                    len(attr), 1, 1, 2, 4, 1,
                    # updateAttribute (new)
                    3, len(rs), len(attr), len(typ),
                    TYPES[typ], csum(rs + attr + typ),
                    1, 3, 0, 1, len(attr), len(typ), 1,
                    # inspectAttribute (new)
                    2, len(rs), len(attr),
                    csum(rs + attr), 1, len(typ), 3,
                    0, 1, 1,
                    # profiles (new)
                    1, len(rs), csum(rs), 1, 1,
                    len(prof), 3, 0, 1, 1,
                    # saveProfileMapping (new)
                    2, len(rs), len(mapping), mdepth,
                    len(mleaf), csum(rs + mapping),
                    1, 4, 0, 0, 1, len(mapping), 1,
                    # updateImplementationStatus (new)
                    1, len(rs), csum(rs), 1, 4,
                    0, 0, 0, 0, 1, 1,
                    # updateVerificationStatus (new)
                    1, len(rs), csum(rs), 1, 4,
                    0, 0, 0, 0, 1, 1,
                    # createReferences (new)
                    1, len(rs), csum(rs), 1, 4,
                    0, 0, 0, 1, 1,
                    # removeProfile (new)
                    1, len(rs), csum(rs), 1, 3,
                    0, 1, 1,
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
                    f" ua=updateAttribute('{rs}','{attr}',"
                    f"'{typ}');"
                    f" ia=inspectAttribute('{rs}',"
                    f"'{attr}');"
                    f" pr=profiles('{rs}');"
                    " sm=saveProfileMapping("
                    f"'{rs}','{mapping}');"
                    " ui=updateImplementationStatus"
                    f"('{rs}');"
                    " uv=updateVerificationStatus"
                    f"('{rs}');"
                    f" cr=createReferences('{rs}');"
                    f" rp=removeProfile('{rs}');"
                    " s=[a.NumArgs a.RsLength a.NameLength"
                    " a.TypeLength a.TypeCode a.NumOptions"
                    " a.Checksum a.Stored a.NumSettings"
                    " a.NumAttributes a.NumJustifications"
                    " a.Created a.Simulated"
                    " length(a.AttrName) length(a.AttrType)"
                    " length(a.Description)"
                    " a.HasCompatReqSet a.NumCompatSettings"
                    " a.TotalNumSettings"
                    " length(a.Message)>0"
                    " j.NumArgs j.RsLength j.NumOptions"
                    " j.SummaryLength j.Checksum j.Stored"
                    " j.NumSettings j.NumAttributes"
                    " j.NumJustifications j.Created"
                    " j.Simulated length(j.Summary)"
                    " j.HasCompatReqSet j.NumCompatSettings"
                    " j.TotalNumSettings"
                    " length(j.Message)>0"
                    " p.NumArgs p.RsLength p.ValueLength"
                    " p.PathDepth p.LeafLength p.Checksum"
                    " p.Stored p.NumSettings"
                    " p.NumAttributes p.NumJustifications"
                    " p.Imported p.Assigned p.Simulated"
                    " length(p.ProfileFile)"
                    " p.ProfileFileExists p.HasCompatReqSet"
                    " p.NumCompatSettings"
                    " p.TotalNumSettings"
                    " length(p.Message)>0"
                    " gi.NumArgs gi.RsLength gi.HasReqSet"
                    " gi.NumSettings gi.NumAttributes"
                    " gi.NumJustifications gi.Checksum"
                    " gi.Total gi.Implemented gi.Justified"
                    " gi.NoneCount gi.Queried gi.Simulated"
                    " length(gi.RsName) gi.HasCompatReqSet"
                    " gi.NumCompatSettings"
                    " gi.TotalNumSettings"
                    " length(gi.Message)>0"
                    " gv.NumArgs gv.RsLength gv.HasReqSet"
                    " gv.NumSettings gv.NumAttributes"
                    " gv.NumJustifications gv.Checksum"
                    " gv.Total gv.Verified gv.Justified"
                    " gv.NoneCount gv.Queried gv.Simulated"
                    " length(gv.RsName) gv.HasCompatReqSet"
                    " gv.NumCompatSettings"
                    " gv.TotalNumSettings"
                    " length(gv.Message)>0"
                    " x.NumArgs x.RsLength x.HasReqSet"
                    " x.NumSettings x.NumAttributes"
                    " x.NumJustifications x.Checksum"
                    " x.Opened x.Simulated"
                    " length(x.RsName) x.HasCompatReqSet"
                    " x.NumCompatSettings"
                    " x.TotalNumSettings"
                    " length(x.Message)>0"
                    " r.NumArgs r.RsLength r.NumOptions"
                    " r.HasReqSet r.NumSettings"
                    " r.NumAttributes r.NumJustifications"
                    " r.Checksum r.TestsRun r.NumPass"
                    " r.NumFail r.Simulated"
                    " length(r.RsName) r.HasCompatReqSet"
                    " r.NumCompatSettings"
                    " r.TotalNumSettings"
                    " length(r.Message)>0"
                    " d.NumArgs d.RsLength d.NameLength"
                    " d.Checksum d.RegistryRemoved"
                    " d.NumSettings d.NumAttributes"
                    " d.NumJustifications d.Deleted"
                    " d.Simulated length(d.AttrName)"
                    " d.CompatRemoved d.HasCompatReqSet"
                    " d.NumCompatSettings"
                    " d.TotalNumSettings"
                    " length(d.Message)>0"
                    " ua.NumArgs ua.RsLength ua.NameLength"
                    " ua.TypeLength ua.TypeCode"
                    " ua.Checksum ua.Stored"
                    " ua.NumCompatSettings ua.Updated"
                    " ua.Simulated length(ua.AttrName)"
                    " length(ua.AttrType)"
                    " length(ua.Message)>0"
                    " ia.NumArgs ia.RsLength ia.NameLength"
                    " ia.Checksum ia.HasAttribute"
                    " length(ia.AttrType)"
                    " ia.NumCompatSettings ia.Inspected"
                    " ia.Simulated length(ia.Message)>0"
                    " pr.NumArgs pr.RsLength pr.Checksum"
                    " pr.HasCompatReqSet pr.NumProfiles"
                    " length(pr.ProfileFile)"
                    " pr.NumCompatSettings pr.Queried"
                    " pr.Simulated length(pr.Message)>0"
                    " sm.NumArgs sm.RsLength"
                    " sm.ValueLength sm.PathDepth"
                    " sm.LeafLength sm.Checksum sm.Stored"
                    " sm.NumCompatSettings sm.Saved"
                    " sm.MappingFileExists sm.Simulated"
                    " length(sm.MappingFile)"
                    " length(sm.Message)>0"
                    " ui.NumArgs ui.RsLength ui.Checksum"
                    " ui.HasCompatReqSet"
                    " ui.NumCompatSettings ui.Total"
                    " ui.Implemented ui.Updated ui.Queried"
                    " ui.Simulated length(ui.Message)>0"
                    " uv.NumArgs uv.RsLength uv.Checksum"
                    " uv.HasCompatReqSet"
                    " uv.NumCompatSettings uv.Total"
                    " uv.Verified uv.Updated uv.Queried"
                    " uv.Simulated length(uv.Message)>0"
                    " cr.NumArgs cr.RsLength cr.Checksum"
                    " cr.HasCompatReqSet"
                    " cr.NumCompatSettings cr.NumReferences"
                    " cr.Created cr.Queried cr.Simulated"
                    " length(cr.Message)>0"
                    " rp.NumArgs rp.RsLength rp.Checksum"
                    " rp.RegistryRemoved"
                    " rp.NumCompatSettings rp.Removed"
                    " rp.Simulated length(rp.Message)>0];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz813 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 10000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_d1_return_shape(self):
        e = env("h=getImplementationStatus('rs813');"
                " s=h.Total;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_d2_explore_open(self):
        e = env("h=explore('rs813'); s=h.Opened;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d3_add_attribute(self):
        e = env("h=addAttribute('rs813','a813','Edit');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d4_add_justification(self):
        e = env("h=addJustification('rs813');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d5_delete_attribute(self):
        e = env("h=deleteAttribute('rs813','a813');"
                " s=h.Deleted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d6_status_counts(self):
        e = env("h=getVerificationStatus('rs813');"
                " s=h.Verified;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_d7_profile_and_tests(self):
        e = env("h=runTests('rs813'); s=h.TestsRun;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_d8_remainder_and_engine(self):
        e = env("h=createReferences('rs813');"
                " s=h.Created;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
