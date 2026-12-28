#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 782 MATLAB Report Generator core (Lane 2).

The family was previously only a rejected candidate
(steps 734/746/754/766/778: the main API is dotted and
its documented absent plain names numbered seven) and
was never fuzzed.  This step builds exactly those seven
documented absent plain names: report, setedit, rptview,
pptview, rptconvert, docview, rpt2api.  Absence of all
seven verified against mr.BUILTINS before building
(total 6301 at the check, moving with parallel lanes;
this file adds exactly 7).  Contracts from official
MathWorks pages: report with no argument opens the
Report Explorer and with a setup file (.rpt) generates
a report from it; setedit opens a setup file in the
Report Explorer; rptview displays a report by extension
or format (html, html-file, docx, pdf) in the
appropriate viewer and converts docx with format pdf;
pptview opens a PowerPoint presentation or converts it
to PDF; rptconvert converts a DocBook XML file to the
requested format (default HTML) with a template or
stylesheet and has -domformatlist / -templatelist /
-formatlist / -stylesheetlist list modes; docview opens
a Word document and performs updatefields,
updatedocxfields, convertdocxtopdf, showdocxaspdf,
unlinkdocxsubdoc, printdoc, savedoc, closedoc, closeapp
and returns [status, message]; rpt2api converts a setup
file to a MATLAB program with the same name and .m
extension, with OpenScript / ClearWorkspace options.
Dotted candidates honestly rejected and catalogued in
D8, none faked: mlreportgen.report.* (Report, Chapter,
TitlePage, TableOfContents, Section, Figure, BaseTable),
mlreportgen.dom.* (Document, Paragraph, Text, Heading,
Table, Image), mlreportgen.ppt.* (Presentation, Slide),
mlreportgen.finder.*, mlreportgen.utils.*,
rptgen.loadRpt, rptgen.cfr_* and any related matlab.*.
No real engine: no file is read or written, no report
is generated, no document is opened or converted;
Generated/Viewed/Converted/Opened/Status are always 0
and no success is faked.  An in-memory analytic core
(path/extension/format/viewer/mode/operation/option
parsing, Simulated 1).  Seeded fuzz (three seeds)
compares against the independent closed-form reference
below.  Deviations D1-D8 in fuzz782-fa.md, pinned
expectedFailure except D7, whose pin step 785 removed
(report now carries an honest FormatCode 0 field; the
setup file itself is still not read).
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("report setedit rptview pptview rptconvert "
         "docview rpt2api").split()
REJECTED = ("Report rptView pptView docView rptConvert "
            "rpt2API setEdit reports rptviews docviews "
            "rptconverter seteditor").split()

EXT_CODE = {"html": 1, "htm": 1, "htmx": 6, "zip": 7,
            "docx": 3, "doc": 10, "rtf": 11, "pdf": 4,
            "pptx": 5, "ppt": 12, "rpt": 8, "xml": 9,
            "m": 13}
FMT_CODE = {"html": 1, "html-file": 2, "docx": 3,
            "pdf": 4, "pptx": 5}
VIEWER = {1: 1, 2: 1, 6: 1, 7: 1, 3: 2, 10: 2, 11: 2,
          4: 3, 5: 4, 12: 4}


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


def csum(path):
    return sum(ord(c) for c in path)


class TestFuzz782(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 7)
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
            "r0=report();"
            " r1=report('demo782.rpt');"
            " se=setedit('dir/demo782.rpt');"
            " rv=rptview('demo782.docx','pdf');"
            " rv2=rptview('demo782.html');"
            " pv=pptview('demo782.pptx');"
            " rc0=rptconvert();"
            " rc1=rptconvert('-stylesheetlist','html');"
            " rc2=rptconvert('demo782.xml');"
            " rc3=rptconvert('demo782.xml','pdf',"
            "'tmpl782');"
            " dv=docview('demo782.docx','updatefields',"
            "'convertdocxtopdf','closeapp');"
            " ra=rpt2api('demo782.rpt');"
            " ra2=rpt2api('demo782.rpt','out782.m',"
            "'OpenScript',1,'ClearWorkspace',0);"
            " s=[r0.NumArgs r0.Explorer r0.Generated"
            " r1.SetupLength r1.BaseLength r1.HasRpt"
            " r1.Explorer se.PathDepth se.Opened"
            " rv.ExtCode rv.FormatCode rv.ViewerCode"
            " rv.Convert rv.Viewed rv2.FormatCode"
            " rv2.ViewerCode pv.IsPptx pv.ViewerCode"
            " rc0.ModeCode rc0.IsList rc1.ModeCode"
            " rc1.IsList rc1.FormatCode rc2.FormatCode"
            " rc2.FormatLength rc3.TemplateLength"
            " rc3.Converted dv.NumOps dv.HasConvert"
            " dv.HasClose dv.Status ra.TargetLength"
            " ra.TargetIsM ra.OpenScript ra.Converted"
            " ra2.TargetLength ra2.OpenScript"
            " ra2.ClearWorkspace ra2.NumOptions];")
        np.testing.assert_allclose(
            val(e),
            [0, 1, 0, 11, 7, 1, 0, 1, 0, 3, 4, 3, 1, 0,
             1, 1, 1, 4, 1, 0, 5, 1, 1, 1, 4, 7, 0, 3,
             1, 1, 0, 9, 1, 0, 0, 8, 1, 0, 2],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=report('a782.rpt','b782.rpt');"
                " s=h.Generated;",
                "h=report(42); s=h.Generated;",
                "h=setedit(); s=h.Opened;",
                "h=rptview('a782.docx','bogus');"
                " s=h.Viewed;",
                "h=rptview(); s=h.Viewed;",
                "h=pptview('a782.pptx','pdf'); s=h.Viewed;",
                "h=rptconvert('-boguslist');"
                " s=h.Converted;",
                "h=rptconvert('-formatlist','html','x');"
                " s=h.Converted;",
                "h=docview('a782.docx','bogusop');"
                " s=h.Status;",
                "h=docview(); s=h.Status;",
                "h=rpt2api(); s=h.Converted;",
                "h=rpt2api('a782.rpt','Bogus',1);"
                " s=h.Converted;",
                "h=rpt2api('a782.rpt','OpenScript',2);"
                " s=h.Converted;"):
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

        ops_pool = ["updatefields", "updatedocxfields",
                    "convertdocxtopdf", "showdocxaspdf",
                    "unlinkdocxsubdoc", "printdoc",
                    "savedoc", "closedoc", "closeapp"]
        for seed in (782, 1782, 2782):
            rng = random.Random(seed)
            for case in range(90):
                word = "w" + "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                prefix = rng.choice(
                    ["", "dir782/", "a/b782/"])
                setup = prefix + word + rng.choice(
                    [".rpt", "", ".RPT"])
                doc_ext = rng.choice(
                    ["docx", "html", "pdf", "htmx", "zip",
                     "pptx"])
                doc = prefix + word + "." + doc_ext
                fmt = rng.choice(
                    ["html", "html-file", "docx", "pdf"])
                ppt = word + rng.choice([".pptx", ".ppt"])
                mode = rng.choice(
                    ["-domformatlist", "-templatelist",
                     "-formatlist", "-stylesheetlist"])
                mode_code = {"-domformatlist": 2,
                             "-templatelist": 3,
                             "-formatlist": 4,
                             "-stylesheetlist": 5}[mode]
                list_fmt = rng.choice(["html", "pdf", ""])
                xml = prefix + word + ".xml"
                conv_fmt = rng.choice(
                    ["html", "pdf", "docx", "html-file"])
                tmpl = rng.choice(["", "tmpl" + word])
                ops = rng.sample(ops_pool,
                                 rng.randint(0, 4))
                target = rng.choice(
                    ["", word + "out.m", prefix + word
                     + ".txt"])
                open_script = rng.randint(0, 1)
                clear_ws = rng.randint(0, 1)
                # independent closed-form reference
                sb, se_, sd = parts(setup)
                db, de, dd = parts(doc)
                pb, pe, pd = parts(ppt)
                xb, xe, xd = parts(xml)
                fmt_code = FMT_CODE[fmt]
                want = [
                    # report(setup)
                    1, len(setup), len(sb), len(se_),
                    int(se_ == "rpt"), sd, csum(setup),
                    0, 0, 1,
                    # setedit(setup)
                    len(setup), len(sb), len(se_),
                    int(se_ == "rpt"), sd, csum(setup),
                    1, 0, 1,
                    # rptview(doc, fmt)
                    len(doc), len(db), len(de),
                    EXT_CODE.get(de, 0), fmt_code,
                    VIEWER.get(fmt_code, 0),
                    int(de == "docx" and fmt == "pdf"),
                    dd, csum(doc), 0, 1,
                    # pptview(ppt)
                    len(ppt), len(pb), len(pe),
                    EXT_CODE.get(pe, 0),
                    int(pe == "pptx"), int(pe == "ppt"),
                    4, pd, csum(ppt), 0, 1,
                    # rptconvert(mode [, list_fmt])
                    1 + bool(list_fmt), len(mode),
                    FMT_CODE.get(list_fmt, 0),
                    len(list_fmt), 0, mode_code, 1, 0,
                    csum(mode), 0, 1,
                    # rptconvert(xml, conv_fmt [, tmpl])
                    2 + bool(tmpl), len(xml),
                    FMT_CODE[conv_fmt], len(conv_fmt),
                    len(tmpl), 0, 0, xd, csum(xml), 0, 1,
                    # docview(doc, ops...)
                    len(doc), len(db), len(de),
                    EXT_CODE.get(de, 0), len(ops),
                    sum(len(o) for o in ops),
                    int("convertdocxtopdf" in ops
                        or "showdocxaspdf" in ops),
                    int("closedoc" in ops
                        or "closeapp" in ops),
                    csum(doc), 0, 1,
                    # rpt2api(setup [, target], options)
                    len(setup),
                    len(target) if target
                    else len(sb) + 2,
                    int(se_ == "rpt"),
                    int(parts(target)[1] == "m")
                    if target else 1,
                    open_script, clear_ws, 2, sd,
                    csum(setup), 0, 1,
                ]
                ops_src = "".join(f",'{o}'" for o in ops)
                list_src = f",'{list_fmt}'" if list_fmt \
                    else ""
                tmpl_src = f",'{tmpl}'" if tmpl else ""
                target_src = f",'{target}'" if target \
                    else ""
                src = (
                    f"r1=report('{setup}');"
                    f" se=setedit('{setup}');"
                    f" rv=rptview('{doc}','{fmt}');"
                    f" pv=pptview('{ppt}');"
                    f" rc1=rptconvert('{mode}'{list_src});"
                    f" rc2=rptconvert('{xml}','{conv_fmt}'"
                    f"{tmpl_src});"
                    f" dv=docview('{doc}'{ops_src});"
                    f" ra=rpt2api('{setup}'{target_src},"
                    f"'OpenScript',{open_script},"
                    f"'ClearWorkspace',{clear_ws});"
                    " s=[r1.NumArgs r1.SetupLength"
                    " r1.BaseLength r1.ExtLength r1.HasRpt"
                    " r1.PathDepth r1.Checksum r1.Explorer"
                    " r1.Generated r1.Simulated"
                    " se.SetupLength se.BaseLength"
                    " se.ExtLength se.HasRpt se.PathDepth"
                    " se.Checksum se.Explorer se.Opened"
                    " se.Simulated"
                    " rv.PathLength rv.BaseLength"
                    " rv.ExtLength rv.ExtCode"
                    " rv.FormatCode rv.ViewerCode"
                    " rv.Convert rv.PathDepth rv.Checksum"
                    " rv.Viewed rv.Simulated"
                    " pv.PathLength pv.BaseLength"
                    " pv.ExtLength pv.ExtCode pv.IsPptx"
                    " pv.IsPpt pv.ViewerCode pv.PathDepth"
                    " pv.Checksum pv.Viewed pv.Simulated"
                    " rc1.NumArgs rc1.SrcLength"
                    " rc1.FormatCode rc1.FormatLength"
                    " rc1.TemplateLength rc1.ModeCode"
                    " rc1.IsList rc1.PathDepth"
                    " rc1.Checksum rc1.Converted"
                    " rc1.Simulated"
                    " rc2.NumArgs rc2.SrcLength"
                    " rc2.FormatCode rc2.FormatLength"
                    " rc2.TemplateLength rc2.ModeCode"
                    " rc2.IsList rc2.PathDepth"
                    " rc2.Checksum rc2.Converted"
                    " rc2.Simulated"
                    " dv.PathLength dv.BaseLength"
                    " dv.ExtLength dv.ExtCode dv.NumOps"
                    " dv.OpsLength dv.HasConvert"
                    " dv.HasClose dv.Checksum dv.Status"
                    " dv.Simulated"
                    " ra.SrcLength ra.TargetLength"
                    " ra.HasRpt ra.TargetIsM"
                    " ra.OpenScript ra.ClearWorkspace"
                    " ra.NumOptions ra.PathDepth"
                    " ra.Checksum ra.Converted"
                    " ra.Simulated];")
                e = env(src)
                check(val(e), want)
                cases += 1
        print(f"fuzz782 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented docview returns [status, message]
        # and rptconvert returns a path; analytic core
        # returns structs
        e = env("[st,msg]=docview('demo782.docx'); s=st;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_explorer_generation(self):
        # documented report(setup) generates a report and
        # setedit opens the Report Explorer; nothing runs
        e = env("h=report('demo782.rpt'); s=h.Generated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_real_viewers(self):
        # documented rptview/pptview display in a real
        # viewer and convert docx/pptx to PDF; Viewed is 0
        e = env("h=rptview('demo782.docx','pdf');"
                " s=h.Viewed;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_real_conversion_lists(self):
        # documented rptconvert converts DocBook XML and
        # list modes return real format/template/
        # stylesheet lists; Converted is 0
        e = env("h=rptconvert('demo782.xml','pdf');"
                " s=h.Converted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_word_operations(self):
        # documented docview operations run in Word
        # (Windows) / soffice; Status stays 0
        e = env("h=docview('demo782.docx',"
                "'convertdocxtopdf','closeapp');"
                " s=h.Status;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_rpt2api_file(self):
        # documented rpt2api writes a .m program file;
        # analytic core writes nothing
        e = env("h=rpt2api('demo782.rpt');"
                " s=h.Converted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_dotted_api_absent(self):
        # documented mlreportgen.report.Report /
        # mlreportgen.dom.Document / mlreportgen.ppt.*
        # / rptgen.loadRpt remain absent
        e = env("s=mlreportgen.report.Report"
                "('demo782','pdf');")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
