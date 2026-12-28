#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 766 GUIDE/UI dialogs core (Lane 2).

Candidates from the brief: MATLAB Report Generator had 7
absent documented plain names, Simulink Real-Time 11,
MATLAB Web App Server 4, GPU Coder 2, Simulink Test 3,
Requirements Toolbox 3, System Composer 2 and Mixed-Signal
Blockset 2; their main APIs are dotted (mlreportgen.*,
sltest.*, slreq.*, systemcomposer.*, coder.gpu.*), so all
eight were rejected below twenty.  Database, Text
Analytics, Audio, Sensor Fusion, Navigation, UAV, Robotics,
Automated Driving, Lidar, Radar, Phased Array, Antenna,
SerDes, Parallel Computing, Fixed-Point and HDL Coder were
closed in earlier steps.  GUIDE/UI dialogs, left eligible
by step 762, was chosen: 32 absent documented plain names,
absence verified against mr.BUILTINS before building
(total 6149 at the check, moving with parallel lanes);
this file adds exactly 32.  Contracts from the official
MathWorks reference: msgbox/errordlg/warndlg/helpdlg with
default titles, questdlg default button, inputdlg default
answers, listdlg ListString/InitialValue/SelectionMode,
uigetfile/uiputfile filter and three outputs, uigetdir,
uigetpref, uigetcolor/uisetcolor/uisetfont, guide/guidata/
guihandles, uicontrol default Style pushbutton, uipanel,
uibuttongroup, uimenu, uicontextmenu, uitoolbar,
uipushtool, uitoggletool, uisplittool, dialog, uistack,
waitbar, uialert, uiconfirm Options/DefaultOption,
uiprogressdlg Value.  No real window, dialog, file dialog,
rendering or user: an in-memory analytic core (property
structs, documented default selection, filter/filename
parsing, waitbar fraction clamping, control Value
normalisation, uistack permutation).  Seeded fuzz (three
seeds) compares against independent references below.
Deviations D1-D8 in fuzz766-fa.md, all pinned
expectedFailure.
"""
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("guide guidata guihandles uigetfile uiputfile "
         "uigetdir uigetpref uigetcolor uisetcolor "
         "uisetfont msgbox errordlg warndlg helpdlg "
         "questdlg inputdlg listdlg dialog uicontrol "
         "uipanel uibuttongroup uimenu uicontextmenu "
         "uitoolbar uipushtool uitoggletool uisplittool "
         "uistack waitbar uialert uiconfirm "
         "uiprogressdlg").split()
REJECTED = ("msgBox errorDlg questDlg inputDlg listDlg "
            "uiGetFile waitBar guiData uiControl uiPanel "
            "progressbar messagebox").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def clamp01(x):
    return min(1.0, max(0.0, x))


def stack_ref(order, index, opt, step):
    """Independent uistack permutation (front-to-back)."""
    order = list(order)
    item = order.pop(index - 1)
    if opt == "top":
        new = 0
    elif opt == "bottom":
        new = len(order)
    elif opt == "up":
        new = max(0, index - 1 - step)
    else:
        new = min(len(order), index - 1 + step)
    order.insert(new, item)
    return order, new + 1


class TestFuzz766(unittest.TestCase):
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
            "h=msgbox('Done','Info','help','modal');"
            " e1=errordlg('Bad'); w=warndlg('Careful');"
            " hd=helpdlg('Use');"
            " b=questdlg('Go?','Q','Yes','No','Cancel',"
            "'Cancel');"
            " a=inputdlg({'Name','Age'},'T',[1 1],"
            "{'vafa','19'});"
            " [sel,ok]=listdlg('ListString',{'a','b','c'},"
            "'SelectionMode','multiple','InitialValue',"
            "[1 3]);"
            " [f,p,i]=uigetfile({'*.m','*.mat'},'Pick',"
            "'data/x.mat');"
            " c=uigetcolor([1 0.5 0]);"
            " g=guide('app.fig');"
            " hd2=guidata(dialog(),7);"
            " s=[h.Modal h.MessageLength"
            " strcmp(e1.Title,'Error Dialog')"
            " strcmp(w.Title,'Warning Dialog')"
            " strcmp(hd.Icon,'help') strcmp(b,'Cancel')"
            " strcmp(a{2},'19') sel ok i"
            " strcmp(f,'x.mat') strcmp(p,'data/') c"
            " g.IsFig guidata(hd2)];")
        np.testing.assert_allclose(
            val(e),
            [1, 4, 1, 1, 1, 1, 1, 1, 3, 1, 2, 1, 1,
             1, 0.5, 0, 1, 7],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=msgbox('x','t','bogus'); s=h.Modal;",
                "b=questdlg('q','t','Yes','No','Maybe');"
                " s=strcmp(b,'Yes');",
                "a=inputdlg({'a','b'},'t',1,{'x'});"
                " s=length(a);",
                "[sel,ok]=listdlg('ListString',{'a'},"
                "'InitialValue',2); s=sel;",
                "[f,p,i]=uigetfile('m','Pick'); s=i;",
                "c=uigetcolor([2 0 0]); s=c(1);",
                "g=guide('app.txt'); s=g.IsFig;",
                "h=uicontrol('Style','bogus'); s=h.Area;",
                "h=uicontrol('Min',1,'Max',1); s=h.Area;",
                "h=dialog(); h.Order=[1 2]; h.Index=3;"
                " h=uistack(h,'up'); s=h.Index;",
                "h=uialert(0,'x','t','Icon','bogus');"
                " s=h.Modal;",
                "b=uiconfirm(0,'x','t','Options',{'a'},"
                "'DefaultOption',2); s=strcmp(b,'a');"):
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

        for seed in (766, 1766, 2766):
            rng = random.Random(seed)
            for case in range(90):
                word = "".join(rng.choice("abcXYZ09")
                               for _ in range(rng.randint(1, 9)))
                title = "".join(rng.choice("defUVW")
                                for _ in range(rng.randint(1, 6)))
                buttons = ["Yes", "No", "Cancel"]
                default = rng.choice(buttons)
                items = [f"item{i}" for i in range(6)]
                sel = sorted(rng.sample(range(1, 7),
                                        rng.randint(1, 3)))
                ext = rng.choice(["m", "mat"])
                color = [rng.random() for _ in range(3)]
                font = rng.randint(6, 24)
                lo = rng.uniform(-5, 0)
                hi = lo + rng.uniform(0.5, 10)
                value = rng.uniform(lo - 2, hi + 2)
                pos = [rng.uniform(0, 50), rng.uniform(0, 50),
                       rng.uniform(1, 200),
                       rng.uniform(1, 200)]
                order = list(range(1, 6))
                rng.shuffle(order)
                index = rng.randint(1, 5)
                opt = rng.choice(["up", "down", "top",
                                  "bottom"])
                step = rng.randint(1, 3)
                new_order, new_index = stack_ref(
                    order, index, opt, step)
                n = rng.randint(-200, 1200)
                if n % 10 == 5:
                    n += 1
                frac = n / 1000.0
                m = rng.randint(-200, 1200)
                if m % 10 == 5:
                    m += 1
                pval = m / 1000.0
                icon = rng.choice(["error", "warning",
                                   "info", "success", "none"])
                options = ["Alpha", "Beta", "Gamma"]
                dopt = rng.randint(1, 3)
                data = rng.uniform(-100, 100)
                src = (
                    f"h=msgbox('{word}','{title}');"
                    f" e1=errordlg('{word}');"
                    f" b=questdlg('q','t','Yes','No',"
                    f"'Cancel','{default}');"
                    f" a=inputdlg({{'p1','p2'}},'t',1,"
                    f"{{'{word}','{title}'}});"
                    f" [sel,ok]=listdlg('ListString',"
                    f"{{'item0','item1','item2','item3',"
                    f"'item4','item5'}},'SelectionMode',"
                    f"'multiple','InitialValue',"
                    f"{fmt(sel)});"
                    f" [f,p,i]=uigetfile({{'*.m','*.mat'}},"
                    f"'Pick','data/x.{ext}');"
                    f" [f2,p2,i2]=uiputfile('*.{ext}',"
                    f"'Save');"
                    f" d=uigetdir('data','Pick');"
                    f" pr=uigetpref('g','p','t','q',"
                    f"{{'Yes','No'}});"
                    f" c=uigetcolor({fmt(color)});"
                    f" c2=uisetcolor({fmt(color)});"
                    f" fo=uisetfont(struct('FontSize',"
                    f"{font}));"
                    f" g=guide('app.fig');"
                    f" hd=guidata(dialog(),{data!r});"
                    f" gh=guihandles(struct('a',1,'b',2,"
                    f"'c',3));"
                    f" ctl=uicontrol('Style','slider',"
                    f"'Min',{lo!r},'Max',{hi!r},"
                    f"'Value',{value!r},'Position',"
                    f"{fmt(pos)});"
                    f" pn=uipanel('Position',{fmt(pos)});"
                    f" bg=uibuttongroup('SelectedIndex',2);"
                    f" mn=uimenu('Label','File',"
                    f"'Position',3);"
                    f" cm=uicontextmenu(); tb=uitoolbar();"
                    f" pt=uipushtool();"
                    f" tt=uitoggletool('State','on');"
                    f" st=uisplittool();"
                    f" dg=dialog('Position',{fmt(pos)});"
                    f" dg.Order={fmt(order)};"
                    f" dg.Index={index};"
                    f" dg=uistack(dg,'{opt}',{step});"
                    f" wb=waitbar({frac!r},'Working');"
                    f" al=uialert(0,'{word}','{title}',"
                    f"'Icon','{icon}');"
                    f" cf=uiconfirm(0,'q','t','Options',"
                    f"{{'Alpha','Beta','Gamma'}},"
                    f"'DefaultOption',{dopt});"
                    f" pg=uiprogressdlg(0,'Title','{title}',"
                    f"'Value',{pval!r});"
                    f" s=[h.MessageLength h.TitleLength"
                    f" strcmp(e1.Title,'Error Dialog')"
                    f" strcmp(b,'{default}')"
                    f" strcmp(a{{1}},'{word}')"
                    f" strcmp(a{{2}},'{title}') length(a)"
                    f" sel ok i i2"
                    f" strcmp(f,'x.{ext}')"
                    f" strcmp(p,'data/')"
                    f" strcmp(f2,'untitled.{ext}')"
                    f" strcmp(d,'data') strcmp(pr,'Yes')"
                    f" c c2 fo.FontSize g.IsFig guidata(hd)"
                    f" gh.NumHandles ctl.NormalizedValue"
                    f" ctl.Area pn.Area bg.SelectedIndex"
                    f" mn.Position cm.NumChildren"
                    f" tb.NumChildren"
                    f" strcmp(pt.Enable,'on')"
                    f" strcmp(tt.State,'on')"
                    f" strcmp(st.State,'off') dg.Order"
                    f" dg.Index wb.Fraction wb.Percent"
                    f" strcmp(al.Icon,'{icon}') al.Modal"
                    f" strcmp(cf,'{options[dopt - 1]}')"
                    f" pg.Value pg.Percent];")
                e = env(src)
                check(val(e), [
                    len(word), len(title), 1, 1, 1, 1, 2,
                    *sel, 1,
                    1 if ext == "m" else 2, 1, 1, 1, 1, 1, 1,
                    *color, *color, font, 1, data, 3,
                    clamp01((value - lo) / (hi - lo)),
                    pos[2] * pos[3], pos[2] * pos[3], 2, 3,
                    0, 0, 1, 1, 1, *new_order, new_index,
                    clamp01(frac),
                    round(100 * clamp01(frac)),
                    1, 1, 1, clamp01(pval),
                    round(100 * clamp01(pval))])
                cases += 1
        print(f"fuzz766 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D2/D3/D5/D7 pins (expectedFailure); D1/D4/D6/D8
    # pins removed by step 769 (ext_compat769.py) ----


    @unittest.expectedFailure
    def test_d2_user_interaction(self):
        # documented questdlg returns '' when the user
        # closes the dialog; simulated core has no user
        # and always returns the default button
        e = env("b=questdlg('q','t','Yes','No','Yes');"
                " s=strcmp(b,'');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_file_dialog_filesystem(self):
        # documented uigetfile can return 0 on cancel and
        # sees the real filesystem; simulated core always
        # returns the simulated name
        e = env("[f,p,i]=uigetfile('*.m','Pick',"
                "'nope/x.m'); s=f;")
        self.assertEqual(val(e)[0], 0)


    @unittest.expectedFailure
    def test_d5_guide_editor(self):
        # documented guide opens the GUIDE editor;
        # simulated core opens nothing
        e = env("g=guide('app.fig'); s=g.EditorOpen;")
        self.assertEqual(val(e)[0], 1)


    @unittest.expectedFailure
    def test_d7_waitbar_range(self):
        # documented waitbar fraction is the value as
        # given; simulated core clamps it to [0,1]
        e = env("h=waitbar(1.5,'x'); s=h.Fraction;")
        self.assertGreater(val(e)[0], 1)



if __name__ == "__main__":
    unittest.main()
