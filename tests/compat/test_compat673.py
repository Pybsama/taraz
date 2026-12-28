#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 673 Simulink compat.

D1-D8 of step 670 (fuzz670-fa.md) addressed in
ext_compat673.py: 29 overrides and 6 new documented
configuration-set names (getActiveConfigSet, getConfigSet,
getConfigSets, attachConfigSet, detachConfigSet,
setActiveConfigSet) plus the Simulink.ConfigSet object.
Witnesses: documented MathWorks contracts (save_system
writing a file that load_system reads back after bdclose,
save_system(sys,[],Name,Value) options and ErrorIfShadowed,
close_system(sys,saveflag)/(sys,newsys), simulink/
start_simulink/open_system/bdclose/delete_block/add_param/
delete_param with no output, new_system(name,'Library'/
'Subsystem') with bdIsLibrary/bdIsSubsystem, nested
model/sub/block paths, getfullname of a line handle,
set_param on an add_param parameter, find_system
SearchUnderMasks/FollowLinks/SearchInsideLibraryLinks/
MatchFilter constraints, new_system/add_block setting the
current system/block, get_param(0,'CurrentSystem'),
replace_block parameter-value form and built-in block
types Gain/Integrator/Constant with documented defaults,
the official configuration-set copy/attach/activate
workflow), independent recomputation (save/load round-trip
block/line/parameter counts, nested find_system counts,
addterms port counts), and logical bdIs* outputs.  One
expectedFailure pin per defect for the unverified
remainder.  The step-670 fuzz basket still reports
cases=36 elements=2742 mismatches=0; its D2-D7 pins were
removed (6), D1 stays pinned.
"""
import glob
import os
import unittest

import numpy as np

import mr

OVERRIDES = ("simulink start_simulink isSimulinkStarted "
             "load_system open_system save_system bdclose "
             "close_system new_system add_block add_line "
             "set_param get_param delete_block delete_line "
             "add_param delete_param hilite_system "
             "find_system addterms replace_block getfullname "
             "getSimulinkBlockHandle bdIsLoaded bdIsDirty "
             "bdIsLibrary bdIsSubsystem gcb gcbh").split()
NEW = ("getActiveConfigSet getConfigSet getConfigSets "
       "attachConfigSet detachConfigSet "
       "setActiveConfigSet").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def close_quietly(model):
    try:
        env(f"bdclose('{model}');")
    except Exception:
        pass


def tearDownModule():
    for path in glob.glob("m673*.slx"):
        os.remove(path)


class TestCompat673(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 29)
        self.assertEqual(len(NEW), 6)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS, n)

    def test_help_examples_run(self):
        for n in OVERRIDES + NEW:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            mr.run_source(example)

    # ----- D1: save/load file round-trip -----
    def test_d1_roundtrip(self):
        try:
            e = env(
                "new_system('m673t1'); "
                "add_block('sldelib/Queue','m673t1/q'); "
                "add_block('built-in/Gain','m673t1/g'); "
                "add_line('m673t1','q/1','g/1'); "
                "add_param('m673t1','MyParam','7'); "
                "set_param('m673t1','StopTime','42'); "
                "f=save_system('m673t1'); "
                "bdclose('m673t1'); "
                "h=load_system('m673t1'); "
                "p=find_system('m673t1','Type','block'); "
                "u=find_system('m673t1','FindAll','on',"
                "'Type','line'); "
                "s=[strcmp(f,'m673t1.slx') h>0 numel(p) "
                "numel(u) "
                "strcmp(get_param('m673t1','MyParam'),'7') "
                "strcmp(get_param('m673t1','StopTime'),'42') "
                "strcmp(get_param('m673t1/g','BlockType'),"
                "'Gain') bdIsDirty('m673t1')];")
            np.testing.assert_allclose(
                get(e).ravel(), [1, 1, 2, 1, 1, 1, 1, 0])
            self.assertTrue(os.path.isfile("m673t1.slx"))
            # set_param on the restored added parameter
            e = env("set_param('m673t1','MyParam','9'); "
                    "s=strcmp(get_param('m673t1','MyParam'),"
                    "'9');")
            np.testing.assert_allclose(get(e).ravel(), [1])
        finally:
            close_quietly("m673t1")

    def test_d1_open_and_handle_load_from_file(self):
        try:
            env("new_system('m673t2'); "
                "add_block('built-in/Gain','m673t2/g'); "
                "save_system('m673t2'); bdclose('m673t2');")
            e = env("h=getSimulinkBlockHandle('m673t2/g',"
                    "true); s=[h>0 bdIsLoaded('m673t2')]; "
                    "bdclose('m673t2'); "
                    "open_system('m673t2'); "
                    "t=[bdIsLoaded('m673t2') "
                    "strcmp(gcs(),'m673t2')];")
            np.testing.assert_allclose(get(e).ravel(), [1, 1])
            np.testing.assert_allclose(get(e, "t").ravel(),
                                       [1, 1])
        finally:
            close_quietly("m673t2")

    # ----- D2: no-output contracts -----
    def test_d2_no_output(self):
        env("simulink(); start_simulink(); "
            "new_system('m673t3'); open_system('m673t3'); "
            "add_block('built-in/Gain','m673t3/g'); "
            "add_param('m673t3','P','1'); "
            "delete_param('m673t3','P'); "
            "delete_block('m673t3/g'); bdclose('m673t3');")
        for src in ("x=simulink();", "x=start_simulink();",
                    "new_system('m673t3b'); "
                    "x=open_system('m673t3b');",
                    "x=bdclose('m673t3b');",
                    "new_system('m673t3c'); "
                    "x=add_param('m673t3c','P','1');",
                    "x=delete_param('m673t3c','P');",
                    "add_block('built-in/Gain','m673t3c/g'); "
                    "x=delete_block('m673t3c/g');"):
            with self.assertRaises(Exception, msg=src):
                env(src)
        close_quietly("m673t3b")
        close_quietly("m673t3c")

    # ----- D3: save/close options -----
    def test_d3_save_options(self):
        try:
            e = env(
                "new_system('m673t4'); "
                "f=save_system('m673t4',[],'AllowPrompt',"
                "false,'SaveDirtyReferencedModels','on',"
                "'OverwriteIfChangedOnDisk',true); "
                "s=[strcmp(f,'m673t4.slx') "
                "strcmp(get_param('m673t4','FileName'),"
                "'m673t4.slx')];")
            np.testing.assert_allclose(get(e).ravel(), [1, 1])
            with self.assertRaises(Exception):
                # documented example shape: 'max' is shadowed
                env("save_system('m673t4','max',"
                    "'ErrorIfShadowed',true);")
            with self.assertRaises(Exception):
                env("save_system('m673t4',[],'ExportToXML',"
                    "true);")
            with self.assertRaises(Exception):
                env("save_system('m673t4',[],'Bogus673',true);")
        finally:
            close_quietly("m673t4")

    def test_d3_close_system_forms(self):
        try:
            env("new_system('m673t5'); "
                "add_block('built-in/Gain','m673t5/g'); "
                "close_system('m673t5',1);")
            self.assertTrue(os.path.isfile("m673t5.slx"))
            e = env("load_system('m673t5'); "
                    "s=numel(find_system('m673t5','Type',"
                    "'block')); close_system('m673t5',0); "
                    "t=bdIsLoaded('m673t5');")
            np.testing.assert_allclose(get(e).ravel(), [1])
            np.testing.assert_allclose(get(e, "t").ravel(), [0])
            env("new_system('m673t5b'); "
                "close_system('m673t5b','m673t5c');")
            self.assertTrue(os.path.isfile("m673t5c.slx"))
            # no-argument close of a dirty current model
            env("new_system('m673t5d'); "
                "load_system('m673t5d'); "
                "add_block('built-in/Gain','m673t5d/g');")
            with self.assertRaises(Exception):
                env("close_system();")
            env("close_system('m673t5d',0);")
        finally:
            for m in ("m673t5", "m673t5b", "m673t5d"):
                close_quietly(m)
            for f in ("m673t5c.slx",):
                if os.path.isfile(f):
                    os.remove(f)

    # ----- D4: library/subsystem, nesting, line fullname --
    def test_d4_kinds_and_untitled(self):
        try:
            e = env(
                "new_system('m673t6lib','Library'); "
                "new_system('m673t6sub','Subsystem'); "
                "new_system('m673t6mdl','Model'); "
                "h1=new_system(); h2=new_system(); "
                "s=[bdIsLibrary('m673t6lib') "
                "bdIsSubsystem('m673t6sub') "
                "bdIsLibrary('m673t6mdl') "
                "strcmp(get_param(h1,'Name'),'untitled') "
                "strcmp(get_param(h2,'Name'),'untitled1')];")
            np.testing.assert_allclose(
                get(e).ravel(), [1, 1, 0, 1, 1])
            with self.assertRaises(Exception):
                env("new_system('simulink');")
        finally:
            for m in ("m673t6lib", "m673t6sub", "m673t6mdl",
                      "untitled", "untitled1"):
                close_quietly(m)

    def test_d4_nested_paths(self):
        try:
            e = env(
                "new_system('m673t7'); "
                "add_block('built-in/SubSystem','m673t7/sub'); "
                "add_block('built-in/Gain','m673t7/sub/g'); "
                "add_block('built-in/Integrator',"
                "'m673t7/sub/i'); "
                "l=add_line('m673t7/sub','g/1','i/1'); "
                "p=find_system('m673t7','Type','block'); "
                "q=find_system('m673t7','SearchDepth',1,"
                "'Type','block'); "
                "h=getSimulinkBlockHandle('m673t7/sub/g'); "
                "set_param('m673t7/sub/g','Gain','5'); "
                "s=[numel(p) numel(q) "
                "strcmp(getfullname(h),'m673t7/sub/g') "
                "strcmp(getfullname(l),'m673t7/sub') "
                "strcmp(get_param('m673t7/sub/g','Gain'),'5') "
                "strcmp(get_param('m673t7/sub/g','Parent'),"
                "'m673t7/sub') "
                "strcmp(gcb(),'m673t7/sub/i')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [3, 1, 1, 1, 1, 1, 1])
            e = env("delete_block('m673t7/sub/g'); "
                    "s=[numel(find_system('m673t7','Type',"
                    "'block')) "
                    "getSimulinkBlockHandle('m673t7/sub/g')];")
            np.testing.assert_allclose(get(e).ravel(), [2, -1])
            # new model based on the subsystem (documented)
            e = env("new_system('m673t7b','Model',"
                    "'m673t7/sub'); "
                    "s=numel(find_system('m673t7b','Type',"
                    "'block'));")
            np.testing.assert_allclose(get(e).ravel(), [1])
        finally:
            close_quietly("m673t7")
            close_quietly("m673t7b")

    # ----- D5: added params, find constraints -----
    def test_d5_set_param_added_and_constraints(self):
        try:
            e = env(
                "new_system('m673t8'); "
                "add_param('m673t8','P','1'); "
                "set_param('m673t8','P','9'); "
                "add_block('built-in/SubSystem','m673t8/sub'); "
                "add_block('built-in/Gain','m673t8/sub/g'); "
                "add_block('built-in/Gain','m673t8/top'); "
                "p=find_system('m673t8','BlockType','Gain',"
                "'SearchUnderMasks','all','FollowLinks','on',"
                "'SearchInsideLibraryLinks','off'); "
                "q=find_system('m673t8','BlockType','Gain',"
                "'LookUnderMasks','none'); "
                "s=[strcmp(get_param('m673t8','P'),'9') "
                "numel(p) numel(q)];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 2, 2])
            with self.assertRaises(Exception):
                env("p=find_system('m673t8',"
                    "'SearchUnderMasks','bogus673');")
            with self.assertRaises(Exception):
                env("p=find_system('m673t8','FollowLinks',"
                    "'maybe');")
        finally:
            close_quietly("m673t8")

    def test_d5_match_filter(self):
        try:
            e = env(
                "new_system('m673t9'); "
                "add_block('built-in/Gain','m673t9/a'); "
                "add_block('built-in/Integrator','m673t9/b'); "
                "ha=getSimulinkBlockHandle('m673t9/a'); "
                "p=find_system('m673t9','Type','block',"
                "'MatchFilter',@(h) h==ha); "
                "s=[numel(p) strcmp(p{1},'m673t9/a')];")
            np.testing.assert_allclose(get(e).ravel(), [1, 1])
        finally:
            close_quietly("m673t9")

    # ----- D6: current system/block -----
    def test_d6_current_tracking(self):
        try:
            e = env(
                "new_system('m673t10a'); "
                "a=strcmp(gcs(),'m673t10a'); "
                "new_system('m673t10b'); "
                "add_block('built-in/Gain','m673t10a/g'); "
                "b=strcmp(gcs(),'m673t10a'); "
                "c=strcmp(gcb(),'m673t10a/g'); "
                "set_param(0,'CurrentSystem','m673t10b'); "
                "s=[a b c strcmp(gcs(),'m673t10b') "
                "strcmp(get_param(0,'CurrentSystem'),"
                "'m673t10b')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1, 1, 1])
        finally:
            close_quietly("m673t10a")
            close_quietly("m673t10b")

    # ----- D7: built-in types, replace forms, addterms ---
    def test_d7_builtin_defaults(self):
        try:
            e = env(
                "new_system('m673t11'); "
                "add_block('built-in/Gain','m673t11/g'); "
                "add_block('built-in/Integrator','m673t11/i'); "
                "add_block('built-in/Constant','m673t11/c'); "
                "add_block('simulink/Math Operations/Sum',"
                "'m673t11/s'); "
                "s=[strcmp(get_param('m673t11/g','Gain'),'1') "
                "strcmp(get_param('m673t11/i',"
                "'InitialCondition'),'0') "
                "strcmp(get_param('m673t11/c','Value'),'1') "
                "strcmp(get_param('m673t11/s','Inputs'),'++')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1, 1])
        finally:
            close_quietly("m673t11")

    def test_d7_replace_forms(self):
        try:
            e = env(
                "new_system('m673t12'); "
                "add_block('built-in/Gain','m673t12/a',"
                "'Gain','2'); "
                "add_block('built-in/Gain','m673t12/b',"
                "'Gain','3'); "
                "add_block('built-in/Integrator','m673t12/i'); "
                "r=replace_block('m673t12','Gain','2','Sin',"
                "'noprompt'); "
                "q=replace_block('m673t12','BlockType',"
                "'Integrator','Math','noprompt'); "
                "s=[numel(r) strcmp(r{1},'m673t12/a') "
                "strcmp(get_param('m673t12/a','BlockType'),"
                "'Sin') "
                "strcmp(get_param('m673t12/b','BlockType'),"
                "'Gain') numel(q) "
                "strcmp(get_param('m673t12/i','Operator'),"
                "'sqrt')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1, 1, 1, 1])
            with self.assertRaises(Exception):
                env("r=replace_block('m673t12','Gain','Sin');")
        finally:
            close_quietly("m673t12")

    def test_d7_addterms_port_counts(self):
        # Constant: output only; Gain: in+out; Scope: in
        # only; connected Gain output needs no Terminator
        try:
            e = env(
                "new_system('m673t13'); "
                "add_block('built-in/Constant','m673t13/c'); "
                "add_block('built-in/Gain','m673t13/g'); "
                "add_block('built-in/Scope','m673t13/sc'); "
                "add_line('m673t13','g/1','sc/1'); "
                "n=addterms('m673t13'); "
                "p=find_system('m673t13','Type','block'); "
                "s=[n numel(p)];")
            # c out -> Terminator, g in -> Ground: 2 added
            np.testing.assert_allclose(get(e).ravel(), [2, 5])
        finally:
            close_quietly("m673t13")

    # ----- D8: dirty, logical, config sets -----
    def test_d8_dirty_and_logical(self):
        try:
            e = env(
                "new_system('m673t14'); "
                "load_system('m673t14'); "
                "a=bdIsDirty('m673t14'); "
                "add_block('built-in/Gain','m673t14/g'); "
                "b=bdIsDirty('m673t14'); "
                "save_system('m673t14'); "
                "c=bdIsDirty('m673t14'); "
                "set_param('m673t14','StopTime','5'); "
                "d=bdIsDirty('m673t14'); "
                "s=[a b c d islogical(b) "
                "islogical(bdIsLoaded('m673t14')) "
                "strcmp(get_param('m673t14','Dirty'),'on')];")
            np.testing.assert_allclose(
                get(e).ravel(), [0, 1, 0, 1, 1, 1, 1])
        finally:
            close_quietly("m673t14")

    def test_d8_config_set_workflow(self):
        # official workflow: copy active, rename, attach,
        # activate; StopTime follows the active set
        try:
            e = env(
                "new_system('m673t15'); "
                "cs=getActiveConfigSet('m673t15'); "
                "a=strcmp(get_param(cs,'Name'),"
                "'Configuration'); "
                "cp=copy(cs); "
                "set_param(cp,'Name','ConfigCopy'); "
                "set_param(cp,'StopTime','200'); "
                "attachConfigSet('m673t15',cp); "
                "b=numel(getConfigSets('m673t15')); "
                "setActiveConfigSet('m673t15','ConfigCopy'); "
                "s=[a b "
                "strcmp(get_param(getActiveConfigSet("
                "'m673t15'),'Name'),'ConfigCopy') "
                "strcmp(get_param('m673t15','StopTime'),"
                "'200') "
                "isa(getConfigSet('m673t15','Configuration'),"
                "'Simulink.ConfigSet')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 2, 1, 1, 1])
            with self.assertRaises(Exception):
                env("detachConfigSet('m673t15','ConfigCopy');")
            env("detachConfigSet('m673t15','Configuration');")
            e = env("s=numel(getConfigSets('m673t15'));")
            np.testing.assert_allclose(get(e).ravel(), [1])
            # attach conflict and allowRename
            env("cs=Simulink.ConfigSet(); "
                "set_param(cs,'Name','ConfigCopy');")
            with self.assertRaises(Exception):
                env("attachConfigSet('m673t15',cs);")
            e = env("cs=Simulink.ConfigSet(); "
                    "set_param(cs,'Name','ConfigCopy'); "
                    "attachConfigSet('m673t15',cs,true); "
                    "n=getConfigSets('m673t15'); "
                    "s=[numel(n) strcmp(n{2},'ConfigCopy2')];")
            np.testing.assert_allclose(get(e).ravel(), [2, 1])
        finally:
            close_quietly("m673t15")

    # ----- remainder pins, one per defect -----
    @unittest.expectedFailure
    def test_d1_remainder_simulink_library(self):
        # documented load_system('simulink') loads the
        # Simulink library from its file
        try:
            e = env("load_system('simulink'); "
                    "s=bdIsLoaded('simulink');")
            self.assertEqual(float(get(e).ravel()[0]), 1.0)
        finally:
            close_quietly("simulink")

    @unittest.expectedFailure
    def test_d2_remainder_delete_line_no_output(self):
        # documented delete_line returns no output; the
        # step-670 fuzz basket still requests the count
        try:
            env("new_system('m673pin2'); "
                "add_block('built-in/Constant','m673pin2/c'); "
                "add_block('built-in/Gain','m673pin2/g'); "
                "add_line('m673pin2','c/1','g/1');")
            with self.assertRaises(Exception):
                env("x=delete_line('m673pin2','c/1','g/1');")
        finally:
            close_quietly("m673pin2")

    @unittest.expectedFailure
    def test_d3_remainder_slx_format(self):
        # documented .slx is a zip package; the file here
        # is Taraz JSON
        try:
            env("new_system('m673pin3'); "
                "save_system('m673pin3');")
            with open("m673pin3.slx", "rb") as fh:
                magic = fh.read(2)
            self.assertEqual(magic, b"PK")
        finally:
            close_quietly("m673pin3")

    @unittest.expectedFailure
    def test_d4_remainder_find_ports(self):
        # documented find_system Type port returns port
        # handles with FindAll on
        try:
            e = env("new_system('m673pin4'); "
                    "add_block('built-in/Gain','m673pin4/g'); "
                    "u=find_system('m673pin4','FindAll','on',"
                    "'Type','port'); s=numel(u);")
            self.assertGreater(float(get(e).ravel()[0]), 0.0)
        finally:
            close_quietly("m673pin4")

    @unittest.expectedFailure
    def test_d5_remainder_match_variants(self):
        # documented MatchFilter @Simulink.match.
        # activeVariants
        try:
            e = env("new_system('m673pin5'); "
                    "add_block('built-in/Gain','m673pin5/g'); "
                    "p=find_system('m673pin5','MatchFilter',"
                    "@Simulink.match.activeVariants); "
                    "s=numel(p);")
            self.assertEqual(float(get(e).ravel()[0]), 2.0)
        finally:
            close_quietly("m673pin5")

    @unittest.expectedFailure
    def test_d6_remainder_current_block_root(self):
        # documented root parameter CurrentBlock
        try:
            e = env("new_system('m673pin6'); "
                    "add_block('built-in/Gain','m673pin6/g'); "
                    "s=strcmp(get_param(0,'CurrentBlock'),"
                    "'m673pin6/g');")
            self.assertEqual(float(get(e).ravel()[0]), 1.0)
        finally:
            close_quietly("m673pin6")

    @unittest.expectedFailure
    def test_d7_remainder_replace_dialog(self):
        # documented replace_block without 'noprompt'
        # prompts in a dialog; no dialog here
        try:
            e = env("new_system('m673pin7'); "
                    "add_block('built-in/Gain','m673pin7/g'); "
                    "r=replace_block('m673pin7','Gain','Sin'); "
                    "s=numel(r);")
            self.assertEqual(float(get(e).ravel()[0]), 1.0)
        finally:
            close_quietly("m673pin7")

    @unittest.expectedFailure
    def test_d8_remainder_construction_dirty(self):
        # a model modified during construction before the
        # first load is dirty in MATLAB; here construction
        # edits do not dirty (fuzz670 basket semantics)
        try:
            e = env("new_system('m673pin8'); "
                    "add_block('built-in/Gain','m673pin8/g'); "
                    "s=bdIsDirty('m673pin8');")
            self.assertEqual(float(get(e).ravel()[0]), 1.0)
        finally:
            close_quietly("m673pin8")


if __name__ == "__main__":
    unittest.main()
