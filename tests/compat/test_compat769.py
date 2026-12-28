#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 769 GUIDE/UI dialogs compatibility
(Lane 1).

Addresses D1-D8 of fuzz766-fa.md in ext_compat769.py:
34 documented new names (printdlg, pagesetupdlg,
exportsetupdlg, uiaxes, uitable, uitree, uiradiobutton,
uispinner, uigauge, uilamp, uiknob, uiswitch, uitab,
uitabgroup, uigridlayout, ishandle, ishghandle, findobj,
gcbf, gcbo, gco, cla, movegui, inspect, uisave, uiload,
addpref, getpref, setpref, rmpref, ispref, uiwait,
uiresume, shg; absence verified against mr.BUILTINS
before building, total 6185 at the check) and 47
overrides (the 32 step-766 names, 14 generic object
names, and close delegating for non-GUI inputs,
including step-765 External Interfaces objects).
Contracts from official MathWorks pages:
class(msgbox)=matlab.ui.Figure,
class(uicontrol)=matlab.ui.control.UIControl,
class(uipanel)=matlab.ui.container.Panel,
class(uiprogressdlg)=matlab.ui.dialog.ProgressDialog;
guidata(fig,data) attaches in place; guihandles(fig)
has a field per child Tag; uicontrol accepts KeyPressFcn
and the documented property set; questdlg options.Default
and inputdlg options struct and [rows cols] numlines;
uigetfile MultiSelect cell and '*.m;*.mat' filter;
waitbar(x,h,msg) updates in place; addpref/getpref/
setpref/rmpref/ispref preferences and uigetpref records
its choice; ishandle/findobj/cla/movegui/uiwait/
uiresume/shg/inspect/printdlg/pagesetupdlg/
exportsetupdlg/uisave/uiload and the app components.
4 pins removed from test_fuzz766 (D1/D4/D6/D8), 4 remain
(D2 real user, D3 file-dialog cancel, D5 GUIDE editor,
D7 waitbar Fraction clamp).  A real window, user,
rendering, callback execution and dotted matlab.ui.*
cannot exist here; remainders are pinned expectedFailure
below, never claimed closed.
"""
import random
import unittest

import numpy as np

import mr

NEW = ("printdlg pagesetupdlg exportsetupdlg uiaxes "
       "uitable uitree uiradiobutton uispinner uigauge "
       "uilamp uiknob uiswitch uitab uitabgroup "
       "uigridlayout ishandle ishghandle findobj gcbf "
       "gcbo gco cla movegui inspect uisave uiload "
       "addpref getpref setpref rmpref ispref uiwait "
       "uiresume shg").split()
OVERRIDES = (
    "guide guidata guihandles uigetfile uiputfile "
    "uigetdir uigetpref uigetcolor uisetcolor uisetfont "
    "msgbox errordlg warndlg helpdlg questdlg inputdlg "
    "listdlg dialog uicontrol uipanel uibuttongroup "
    "uimenu uicontextmenu uitoolbar uipushtool "
    "uitoggletool uisplittool uistack waitbar uialert "
    "uiconfirm uiprogressdlg class isa isobject "
    "properties methods get set isvalid eq ne delete "
    "copyobj getfield setfield close").split()
REJECTED = ("printDlg pagesetupDlg exportsetupDlg "
            "uiAxes uiTable uiTree uiTab uiSwitch "
            "isHandle findObj moveGui uiWait").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


def fmt(v):
    return "[" + " ".join(repr(float(x)) for x in v) + "]"


def clamp01(x):
    return min(1.0, max(0.0, x))


class TestCompat769(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 34)
        self.assertEqual(len(OVERRIDES), 47)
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

    def test_d1_object_protocol(self):
        e = env(
            "h=msgbox('x'); c=uicontrol(h,'Tag','ok769');"
            " p=uipanel(); pg=uiprogressdlg(0,'Value',0.5);"
            " cp=copyobj(c);"
            " s=[strcmp(class(h),'matlab.ui.Figure')"
            " strcmp(class(c),"
            "'matlab.ui.control.UIControl')"
            " strcmp(class(p),'matlab.ui.container.Panel')"
            " strcmp(class(pg),"
            "'matlab.ui.dialog.ProgressDialog')"
            " isobject(c) isa(c,'handle')"
            " isa(h,'matlab.ui.Figure') ishandle(h)"
            " ishghandle(c) eq(c,c) ne(cp,c)"
            " isvalid(c) h.NumChildren"
            " length(findobj('Tag','ok769'))"
            " length(findobj(h,'Type','uicontrol'))"
            " strcmp(get(c,'Tag'),'ok769')];"
            " set(c,'Position',[0 0 10 5]);"
            " s=[s c.Area]; delete(cp);"
            " s=[s isvalid(cp)]; close(h);"
            " s=[s isvalid(h)];")
        np.testing.assert_allclose(
            val(e), [1] * 13 + [2, 1, 1, 50, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d2_dialog_options_and_prefs(self):
        e = env(
            "b=questdlg('q','t','Yes','No',"
            "struct('Default','No','Interpreter','none'));"
            " a=inputdlg({'Name'},'t',[2 40],{'vafa'},"
            "struct('Resize','on'));"
            " pr=uigetpref('grp769','pref769','T','Q?',"
            "{'Yes','No'});"
            " s=[strcmp(b,'No') strcmp(a{1},'vafa')"
            " strcmp(pr,'Yes')"
            " strcmp(getpref('grp769','pref769'),'Yes')"
            " ispref('grp769','pref769')];"
            " setpref('grp769','pref769','No');"
            " s=[s strcmp(getpref('grp769','pref769'),"
            "'No')]; rmpref('grp769','pref769');"
            " s=[s ispref('grp769','pref769')];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 1, 1, 1, 0],
            rtol=1e-12, atol=1e-12)

    def test_d3_file_dialog_forms(self):
        e = env(
            "[f,p,i]=uigetfile('*.m;*.mat','Pick',"
            "'data/x.mat','MultiSelect','on');"
            " [f2,p2,i2]=uiputfile('*.mat','Save','data/');"
            " sv=uisave({'x'},'out769.mat');"
            " ld=uiload('nope769.mat');"
            " s=[iscell(f) strcmp(f{1},'x.mat')"
            " strcmp(p,'data/') i strcmp(f2,'untitled.mat')"
            " strcmp(p2,'data/') i2"
            " strcmp(sv,'out769.mat') ld.Loaded"
            " ld.FileExists];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1, 2, 1, 1, 1, 1, 0, 0],
            rtol=1e-12, atol=1e-12)

    def test_d4_guidata_guihandles_in_place(self):
        e = env(
            "h=dialog(); guidata(h,42);"
            " c=uicontrol(h,'Tag','btn769');"
            " gh=guihandles(h);"
            " s=[guidata(h) gh.NumHandles"
            " strcmp(gh.Tags{1},'btn769')"
            " eq(gh.btn769,c)];"
            " guidata(1,7); s=[s guidata(1)];")
        np.testing.assert_allclose(
            val(e), [42, 1, 1, 1, 7],
            rtol=1e-12, atol=1e-12)

    def test_d5_guide_honest_fields(self):
        e = env(
            "g=guide('app769.fig');"
            " s=[g.IsFig g.EditorOpen g.FileExists"
            " strcmp(class(g),'matlab.ui.Figure')];")
        np.testing.assert_allclose(
            val(e), [1, 0, 0, 1], rtol=1e-12, atol=1e-12)

    def test_d6_component_properties(self):
        e = env(
            "c=uicontrol('Style','listbox',"
            "'String',{'a','b','c'},'Value',2,"
            "'KeyPressFcn','cb','ButtonDownFcn','bd',"
            "'SliderStep',[0.1 0.2],'ListboxTop',1,"
            "'HorizontalAlignment','left',"
            "'UserData',9,'Position',[0 0 100 40]);"
            " c.Value=3; c.Position=[0 0 50 20];"
            " ax=uiaxes('XLim',[0 10]);"
            " t=uitable('Data',[1 2;3 4]);"
            " sw=uiswitch('Value','On');"
            " s=[c.Area c.Value c.NumItems c.UserData"
            " strcmp(c.KeyPressFcn,'cb')"
            " strcmp(c.String{2},'b') ax.XLim(2)"
            " t.Data(2,2) strcmp(sw.Value,'On')"
            " strcmp(class(ax),'matlab.ui.control.UIAxes')"
            " strcmp(class(t),'matlab.ui.control.Table')];")
        np.testing.assert_allclose(
            val(e), [1000, 3, 3, 9, 1, 1, 10, 4, 1, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_d7_waitbar_update_in_place(self):
        e = env(
            "wb=waitbar(0.25,'a'); wb2=waitbar(1.5,wb,'b');"
            " pg=uiprogressdlg(0,'Value',1.5);"
            " s=[eq(wb,wb2) wb.Fraction wb.RawFraction"
            " wb.Percent strcmp(wb.Message,'b')"
            " pg.Value pg.RawValue];")
        np.testing.assert_allclose(
            val(e), [1, 1, 1.5, 100, 1, 1, 1.5],
            rtol=1e-12, atol=1e-12)

    def test_d8_new_names(self):
        e = env(
            "h=dialog(); p1=printdlg(h);"
            " p2=pagesetupdlg(h); p3=exportsetupdlg(h);"
            " ax=uiaxes(h); tb=uitable(h); tr=uitree(h);"
            " tg=uitabgroup(h); tab=uitab(tg,'Title','M');"
            " gl=uigridlayout(h,[2 3]);"
            " s=[p1.Opened p2.Opened p3.Opened"
            " h.NumChildren gl.NumRows gl.NumColumns"
            " strcmp(tab.Title,'M') ishandle(ax)"
            " ishandle(tb) ishandle(tr)];")
        np.testing.assert_allclose(
            val(e), [0, 0, 0, 5, 2, 3, 1, 1, 1, 1],
            rtol=1e-12, atol=1e-12)

    def test_documented_errors(self):
        for src in (
                "c=uicontrol('Style','bogus'); s=c.Area;",
                "c=uicontrol('BogusProp769',1); s=c.Area;",
                "p=uispinner('Value',200); s=p.Value;",
                "w=uiswitch('Value','Maybe'); s=1;",
                "b=questdlg('q','t','Yes','No',"
                "struct('Default','Maybe')); s=1;",
                "v=getpref('nope769','p'); s=1;",
                "setpref('nope769','p',1); s=1;",
                "h=dialog(); h.BogusProp769=1; s=1;",
                "h=dialog(); h.Type='x'; s=1;",
                "g=uigridlayout([0 3]); s=g.NumRows;",
                "ax=uiaxes('XLim',[5 5]); s=ax.XLim(1);",
                "movegui(dialog(),'sideways'); s=1;"):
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

        for seed in (769, 1769, 2769):
            rng = random.Random(seed)
            for case in range(60):
                tag = f"t{seed}_{case}"
                group = f"g{seed}_{case}"
                word = "".join(
                    rng.choice("abcXYZ09")
                    for _ in range(rng.randint(1, 8)))
                default = rng.choice(["Yes", "No"])
                lo = rng.uniform(-5, 0)
                hi = lo + rng.uniform(0.5, 10)
                value = rng.uniform(lo, hi)
                pos = [rng.uniform(0, 50),
                       rng.uniform(0, 50),
                       rng.uniform(1, 200),
                       rng.uniform(1, 200)]
                pos2 = [0.0, 0.0, rng.uniform(1, 100),
                        rng.uniform(1, 100)]
                data = rng.uniform(-100, 100)
                spin = rng.uniform(0, 200)
                rows, cols = rng.randint(1, 4), \
                    rng.randint(1, 4)
                frac = rng.uniform(-0.5, 1.5)
                frac2 = rng.uniform(-0.5, 1.5)
                pref = rng.uniform(-10, 10)
                src = (
                    f"h=dialog('Tag','{tag}');"
                    f" c=uicontrol(h,'Style','slider',"
                    f"'Min',{lo!r},'Max',{hi!r},"
                    f"'Value',{value!r},"
                    f"'Position',{fmt(pos)},"
                    f"'Tag','{tag}c','KeyPressFcn','cb');"
                    f" guidata(h,{data!r});"
                    f" gh=guihandles(h);"
                    f" sp=uispinner('Value',{spin!r},"
                    f"'Limits',[0 200]);"
                    f" gl=uigridlayout([{rows} {cols}]);"
                    f" wb=waitbar({frac!r},'a');"
                    f" wb2=waitbar({frac2!r},wb,'b');"
                    f" b=questdlg('q','t','Yes','No',"
                    f"struct('Default','{default}'));"
                    f" a=inputdlg({{'p'}},'t',[2 40],"
                    f"{{'{word}'}},struct('Resize','on'));"
                    f" [f,p,i]=uigetfile('*.m;*.mat',"
                    f"'Pick','data/x.mat',"
                    f"'MultiSelect','on');"
                    f" addpref('{group}','p',{pref!r});"
                    f" found=findobj('Tag','{tag}c');"
                    f" cp=copyobj(c);"
                    f" set(c,'Position',{fmt(pos2)});"
                    f" s=[strcmp(class(h),"
                    f"'matlab.ui.Figure')"
                    f" strcmp(class(c),"
                    f"'matlab.ui.control.UIControl')"
                    f" ishandle(h) isobject(c)"
                    f" isa(c,'handle') guidata(h)"
                    f" gh.NumHandles c.NormalizedValue"
                    f" c.Area sp.NormalizedValue"
                    f" gl.NumRows gl.NumColumns"
                    f" wb.Fraction wb.RawFraction"
                    f" eq(wb,wb2) strcmp(b,'{default}')"
                    f" strcmp(a{{1}},'{word}') iscell(f)"
                    f" strcmp(f{{1}},'x.mat') i"
                    f" getpref('{group}','p')"
                    f" length(found) ne(cp,c) eq(c,c)"
                    f" isvalid(c)"
                    f" length(properties(c))>10"
                    f" h.NumChildren"
                    f" strcmp(get(c,'Tag'),'{tag}c')];")
                e = env(src)
                check(val(e), [
                    1, 1, 1, 1, 1, data, 1,
                    clamp01((value - lo) / (hi - lo)),
                    pos2[2] * pos2[3], spin / 200.0,
                    rows, cols, clamp01(frac2), frac2,
                    1, 1, 1, 1, 1, 2, pref, 1, 1, 1, 1,
                    1, 1, 1])
                cases += 1
        print(f"fuzz769 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertEqual(cases, 180)
        self.assertGreaterEqual(elements, 3000)

    # ---- remainders (expectedFailure) ----

    @unittest.expectedFailure
    def test_pin_native_graphics_handle(self):
        # documented figure wraps a native graphics
        # handle; simulated object has none (D1)
        e = env("h=dialog(); s=h.NativeHandle;")
        self.assertGreater(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_real_user_close(self):
        # documented questdlg returns '' when the user
        # closes it; no user exists here (D2)
        e = env("b=questdlg('q','t','Yes','No','Yes');"
                " s=strcmp(b,'');")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_file_dialog_cancel(self):
        # documented uigetfile returns 0 on cancel and
        # sees the filesystem; simulated always names
        # a file (D3)
        e = env("[f,p,i]=uigetfile('*.m','Pick',"
                "'nope/x.m'); s=f;")
        self.assertEqual(val(e)[0], 0)

    @unittest.expectedFailure
    def test_pin_guide_editor(self):
        # documented guide opens the GUIDE editor;
        # simulated opens nothing (D5)
        e = env("g=guide('app.fig'); s=g.EditorOpen;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_callback_execution(self):
        # documented uicontrol Callback runs on click;
        # simulated stores it and never runs it (D6)
        e = env("c=uicontrol('Callback','cb');"
                " s=c.CallbackExecuted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_waitbar_fraction_raw(self):
        # simulated waitbar Fraction is the clamped
        # display value, RawFraction keeps the given
        # value (D7)
        e = env("h=waitbar(1.5,'x'); s=h.Fraction;")
        self.assertGreater(val(e)[0], 1)

    @unittest.expectedFailure
    def test_pin_dotted_ui_api(self):
        # documented dotted matlab.ui.* constructors
        # remain absent (D8)
        e = env("h=matlab.ui.Figure(); s=1;")
        self.assertIn("s", e)

    @unittest.expectedFailure
    def test_pin_real_printer(self):
        # documented printdlg talks to a real printer;
        # simulated names none (D8)
        e = env("p=printdlg(); s=p.PrinterName;")
        self.assertIn("s", e)


if __name__ == "__main__":
    unittest.main()
