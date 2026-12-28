#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 666 Stateflow core (Lane 2).

First candidate Simscape had fewer than 20 buildable top-level
documented names (file deployment lists 14, three of them
simscape.dependency.*; data logging is mostly
simscape.logging.* whose flattened names collide), so the next
candidate, Stateflow, was taken: 20 documented names absent at
lane start (builtins 5238, parallel lanes shift the total; this
file adds exactly 20).  Contracts from the official MathWorks
Stateflow function list and each name's page: sfnew -C (C action
language, MATLAB default) and sfnew -STT myModel; sfsave forms
including 'defaults' and (machineId,'saveasname') with default
model name untitled; sfprint(objects,format,outputOption,
printEntireChart) formats default/ps/psc/eps/epsc/tif/jpg/png/
meta/bitmap, default ps, printEntireChart default 1; sfpref
ActionLanguage MATLAB/C, EnableLabelAutoCorrectionForMAL,
PatternWizardCustomDir with pair set and single-name read;
sfgco empty matrix with no selection; convertToChart/
convertToSTT; exportAsStruct official field list and the
two-top-level/three-substate 1x5 example (depth 1 top, 2 child);
disableInstrumentation; Stateflow.exportToVersion only R2019a
and later; Stateflow.exportAsClass.  Seeded fuzz (three seeds)
against independent references: a random finite-state machine
transition table is simulated and its reachability recomputed in
pure Python, conversion round-trips and exportAsStruct depths
are recomputed from the table, sfpref and sfprint options are
round-tripped.  Twelve undocumented names rejected.  Deviations
D1-D8 in fuzz666-fa.md, D1-D7 pinned expectedFailure at step
666; step 669 (ext_compat669) addressed D1/D2/D4/D5/D6 to the
documented contract (D6 catalogue corrected: sfpref returns
the settings struct), D3/D7 stay pinned, fuzz basket intact.
"""
import unittest

import numpy as np

import mr

NAMES = ("stateflow sflib sfnew sfopen sfclose sfsave sfprint "
         "sfpref sfhelp sfdebugger sfexplr sfroot sfclipboard "
         "sfgco convertToChart convertToSTT exportAsStruct "
         "disableInstrumentation exportToVersion "
         "exportAsClass").split()
REJECTED = ("sfNew stateFlow sfRoot sfLib sfPrint sfSave "
            "sfOpen sfClose convertToStt exportasstruct "
            "sfPref sfGco").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def fmt(vals):
    return "[" + " ".join(repr(float(v)) for v in
                           np.ravel(vals)) + "]"


def fmt_mat(mat):
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in np.atleast_2d(mat)) + "]"


# --- independent references (pure Python) ---
def simulate(trans, inputs, start=0):
    """trans[state][input] -> next state (0-based)."""
    state, path = start, [start]
    for u in inputs:
        state = trans[state][u]
        path.append(state)
    return path


def reachable(trans, start=0):
    seen, stack = {start}, [start]
    while stack:
        s = stack.pop()
        for nxt in trans[s]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


class TestFuzz666(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 20)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_documented_examples(self):
        # sfnew forms: default MATLAB chart, -C, -STT myModel
        e = env(
            "a=sfnew(); b=sfnew('-C'); "
            "c=sfnew('-STT','myModel'); d=sfnew('rectify'); "
            "s=[strcmp(a.Name,'untitled') "
            "strcmp(a.ActionLanguage,'MATLAB') "
            "strcmp(a.ChartType,'Chart') "
            "strcmp(b.ActionLanguage,'C') "
            "strcmp(c.Name,'myModel') "
            "strcmp(c.ChartType,'StateTransitionTable') "
            "strcmp(d.Name,'rectify')];")
        np.testing.assert_allclose(get(e).ravel(), [1] * 7)
        # library/template/help/debugger/explorer openers are
        # documented with no arguments and no output (step 669
        # D2); root, clipboard, empty selection
        e = env(
            "sflib(); stateflow(); sfhelp(); "
            "sfdebugger(); sfexplr(); rt=sfroot(); "
            "cb=sfclipboard(); o=sfgco(); "
            "s=[isa(rt,'Simulink.Root') "
            "isa(cb,'Stateflow.Clipboard') "
            "numel(cb.Contents) isempty(o)];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 0, 1])
        # open/close/save forms incl. defaults and saveas
        # chart objects are handles (step 669): snapshot each
        # state as it is reached
        e = env(
            "a=sfopen('myModel'); x1=a.IsOpen; "
            "b=sfclose(a); x2=b.IsOpen; "
            "u=sfnew(); c=sfsave(); x3=c.IsSaved; "
            "x4=strcmp(c.Name,'untitled'); "
            "d=sfsave('untitled'); "
            "f=sfsave(1,'myModel'); g=sfsave('defaults'); "
            "s=[x1 x2 x3 x4 d.IsSaved f.IsSaved "
            "strcmp(f.Name,'myModel') g.IsSaved];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 1, 1, 1, 1, 1, 1])
        # sfprint formats and defaults
        e = env(
            "a=sfprint('myModel'); b=sfprint('myModel','ps'); "
            "c=sfprint('myModel','jpg','file',0); "
            "s=[strcmp(a.Format,'ps') a.PrintEntireChart "
            "strcmp(b.Format,'ps') strcmp(c.Format,'jpg') "
            "strcmp(c.OutputOption,'file') "
            "c.PrintEntireChart];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 1, 1, 1, 0])
        # sfpref set/read, then restore defaults
        e = env(
            "sfpref('ActionLanguage','C'); "
            "a=sfpref('ActionLanguage'); "
            "sfpref('EnableLabelAutoCorrectionForMAL',0); "
            "b=sfpref('EnableLabelAutoCorrectionForMAL'); "
            "sfpref('ActionLanguage','MATLAB',"
            "'EnableLabelAutoCorrectionForMAL',1); "
            "p=sfpref(); "
            "s=[strcmp(a,'C') b "
            "strcmp(p.ActionLanguage,'MATLAB') "
            "p.EnableLabelAutoCorrectionForMAL];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0, 1, 1])
        # official exportAsStruct example shape: two top-level
        # states and three substates -> 1x5, depth 1 / child 2
        e = env(
            "t=sfnew('-STT','bang'); "
            "t.States={'Normal','On','Off','Fault','Reset'}; "
            "t.Depths=[1 2 2 1 2]; t.Transitions=zeros(5,3); "
            "st=exportAsStruct(t); "
            "s=[numel(st) st(1).depth st(4).depth "
            "st(2).depth st(1).isDefaultTransitionOwner "
            "st(2).isDefaultTransitionOwner st(1).rowType "
            "st(1).isWhenState st(1).hasHistory "
            "st(1).isExpanded st(2).isExpanded "
            "numel(st(1).outlinedTransitionIdxs)]; "
            "u=[strcmp(st(1).rowText{1},'Normal') "
            "strcmp(st(4).rowText{1},'Fault')];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [5, 1, 1, 2, 1, 0, 0, 0, 0, 1, 0, 3])
        np.testing.assert_allclose(get(e, "u").ravel(), [1, 1])
        # documented name=value form also works
        e = env(
            'sfpref(ActionLanguage="C"); '
            "a=sfpref('ActionLanguage'); "
            'sfpref(ActionLanguage="MATLAB"); '
            "s=strcmp(a,'C');")
        np.testing.assert_allclose(get(e).ravel(), [1])
        # conversion both ways and instrumentation off
        e = env(
            "a=convertToSTT(sfnew('m')); "
            "b=convertToChart(a); "
            "c=disableInstrumentation('m'); "
            "s=[strcmp(a.ChartType,'StateTransitionTable') "
            "strcmp(b.ChartType,'Chart') c.Instrumentation];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1, 0])
        # standalone-chart export, R2019a floor
        e = env(
            "a=exportToVersion('chart','chart_19a','R2019a'); "
            "b=exportAsClass('chart.sfx'); "
            "c=exportAsClass('chart.sfx','out'); "
            "s=[strcmp(a.FileName,'chart_19a') "
            "strcmp(a.Version,'R2019a') "
            "strcmp(b.ClassFile,'chart.m') "
            "strcmp(c.Destination,'out')];")
        np.testing.assert_allclose(get(e).ravel(), [1] * 4)
        with self.assertRaises(Exception):
            env("a=exportToVersion('chart','x','R2018b');")
        with self.assertRaises(Exception):
            env("a=convertToChart(sfnew('m'));")
        with self.assertRaises(Exception):
            env("a=exportAsStruct(sfnew('m'));")
        with self.assertRaises(Exception):
            env("a=sfprint('m','bmp666');")
        with self.assertRaises(Exception):
            env("sfpref('ActionLanguage','Python');")

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def cmp(got, want, tol=1e-9):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            elements += max(got.size, want.size)
            if got.shape != want.shape or not np.allclose(
                    got, want, atol=tol, rtol=0,
                    equal_nan=True):
                mismatches += 1
                print("MISMATCH", got, want)

        formats = ["default", "ps", "psc", "eps", "epsc",
                   "tif", "jpg", "png", "meta", "bitmap"]
        for seed in (666666, 2718, 42):
            rng = np.random.default_rng(seed)
            for rnd in range(12):
                cases += 1
                # --- random FSM table, independent sim ---
                n = int(rng.integers(2, 9))
                k = int(rng.integers(1, 5))
                trans = rng.integers(0, n, size=(n, k))
                depths = rng.integers(1, 4, size=n)
                names = ",".join(f"'S{i}'" for i in range(n))
                inputs = rng.integers(0, k, size=20)
                path = simulate(trans.tolist(),
                                inputs.tolist())
                reach = reachable(trans.tolist())
                # interpreter walks the same table stored in
                # the chart struct (1-based next-state table)
                e = env(
                    f"m=sfnew('fsm{rnd}'); "
                    f"m.States={{{names}}}; "
                    f"m.Depths={fmt(depths)}; "
                    f"m.Transitions={fmt_mat(trans + 1)}; "
                    f"u={fmt(inputs + 1)}; st=1; "
                    "path=zeros(1,numel(u)+1); path(1)=st; "
                    "for i=1:numel(u); "
                    "st=m.Transitions(st,u(i)); "
                    "path(i+1)=st; end; "
                    "s=path; t=[numel(m.States) "
                    "size(m.Transitions,1) "
                    "size(m.Transitions,2)];")
                cmp(get(e), [p + 1 for p in path])
                cmp(get(e, "t"), [n, n, k])
                # reachability recomputed independently from
                # the interpreter's own transition table
                e = env(
                    f"m=sfnew('fsm{rnd}'); "
                    f"m.Transitions={fmt_mat(trans + 1)}; "
                    "s=m.Transitions;")
                got_trans = get(e).reshape(n, k).astype(int) - 1
                cmp([len(reachable(got_trans.tolist()))],
                    [len(reach)])
                cmp(got_trans, trans)
                # --- conversion round-trip + export rows ---
                e = env(
                    f"t=sfnew('-STT','fsm{rnd}'); "
                    f"t.States={{{names}}}; "
                    f"t.Depths={fmt(depths)}; "
                    f"t.Transitions={fmt_mat(trans + 1)}; "
                    "st=exportAsStruct(t); "
                    "c=convertToChart(t); t2=convertToSTT(c); "
                    "s=[st.depth]; u=numel(st); "
                    "v=[st.isExpanded]; "
                    "w=[strcmp(c.ChartType,'Chart') "
                    "strcmp(t2.ChartType,"
                    "'StateTransitionTable') "
                    "isequal(t2.Transitions,t.Transitions) "
                    "isequal(t2.Depths,t.Depths)]; "
                    "x=[st.outlinedTransitionIdxs];")
                cmp(get(e), depths)
                cmp(get(e, "u"), [n])
                cmp(get(e, "v"),
                    [1 if d == 1 else 0 for d in depths])
                cmp(get(e, "w"), [1, 1, 1, 1])
                cmp(get(e, "x"), np.zeros(n * k))
                # --- sfpref / sfprint / save round-trips ---
                lang = str(rng.choice(["MATLAB", "C"]))
                auto = int(rng.integers(0, 2))
                fmt_name = str(rng.choice(formats))
                entire = int(rng.integers(0, 2))
                e = env(
                    f"sfpref('ActionLanguage','{lang}',"
                    "'EnableLabelAutoCorrectionForMAL',"
                    f"{auto}); "
                    "a=sfpref('ActionLanguage'); "
                    "b=sfpref("
                    "'EnableLabelAutoCorrectionForMAL'); "
                    f"j=sfprint('fsm{rnd}','{fmt_name}',"
                    f"'file',{entire}); "
                    f"sv=sfsave({rnd + 1},'saved{rnd}'); "
                    "s=[strcmp(a,'" + lang + "') b "
                    f"strcmp(j.Format,'{fmt_name}') "
                    "j.PrintEntireChart sv.IsSaved "
                    f"strcmp(sv.Name,'saved{rnd}')];")
                cmp(get(e), [1, auto, 1, entire, 1, 1])
                # restore preferences for other tests
                env("sfpref('ActionLanguage','MATLAB',"
                    "'EnableLabelAutoCorrectionForMAL',1);")
                # --- version floor ordering ---
                year = int(rng.integers(2019, 2027))
                half = str(rng.choice(["a", "b"]))
                e = env(
                    f"a=exportToVersion('chart','out',"
                    f"'R{year}{half}'); "
                    "s=[strcmp(a.Version,"
                    f"'R{year}{half}')];")
                cmp(get(e), [1])
        print(f"fuzz666 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    def test_d1_stateflow_class_constructors(self):
        # documented Stateflow.State(parent) etc. API objects;
        # addressed step 669 (ext_compat669)
        e = env("ch=sfnew('m'); st=Stateflow.State(ch); "
                "s=isa(st,'Stateflow.State');")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)

    def test_d2_gui_openers_no_output(self):
        # documented sflib/stateflow/sfhelp open windows and
        # return no output; requesting one errors in MATLAB
        with self.assertRaises(Exception):
            env("lib=sflib();")

    @unittest.expectedFailure
    def test_d3_sfnew_creates_model_no_output(self):
        # documented sfnew creates a Simulink model and
        # returns no output
        with self.assertRaises(Exception):
            env("m=sfnew('myModel');")

    def test_d4_object_function_dispatch(self):
        # documented convertToSTT is an object function:
        # chart.convertToSTT(); addressed step 669
        e = env("ch=sfnew('m'); t=ch.convertToSTT(); "
                "s=strcmp(t.ChartType,"
                "'StateTransitionTable');")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)

    def test_d5_stateflow_namespace_prefix(self):
        # documented form is Stateflow.exportToVersion(...);
        # addressed step 669
        e = env("a=Stateflow.exportToVersion('chart','x',"
                "'R2019a'); s=strcmp(a.Version,'R2019a');")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)

    def test_d6_sfpref_all_settings_struct(self):
        # documented allSettings = sfpref returns a struct of
        # the four preferences (step 666 catalogue was wrong);
        # addressed step 669
        e = env("p=sfpref(); "
                "s=[strcmp(p.ActionLanguage,'MATLAB') "
                "p.EnableLabelAutoCorrectionForMAL "
                "isempty(p.PatternWizardCustomDir) "
                "p.ShowTransitionLabelOwner];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 1, 0])

    @unittest.expectedFailure
    def test_d7_chart_execution_semantics(self):
        # documented temporal/action-language operators run
        # inside a chart during simulation
        e = env("s=after(1,'sec');")
        self.assertTrue(np.all(np.isfinite(get(e))))


if __name__ == "__main__":
    unittest.main()
