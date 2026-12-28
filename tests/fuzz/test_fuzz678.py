#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 678 HDL Coder core (Lane 2).

Candidates measured first: Sensor Fusion, Navigation,
Robotics, UAV, Antenna, RF and Medical Imaging were covered
in earlier steps; Simscape, AUTOSAR, SoC, DDS and IEC are
almost all dotted names (simscape.Value, autosar.api) and
dotted calls do not reach BUILTINS in this engine; HDL Coder
was set aside at step 674 with 15 simple documented names and
now has 19 simple documented names absent and was taken
(builtins 5321 at lane start, parallel lanes shift the total;
this file adds exactly 19).  Contracts from the official
MathWorks HDL Coder programmatic-workflow page and each
name's page: makehdl(dut[,Name,Value]) RTL and makehdltb
test bench, TargetLanguage VHDL/Verilog, TargetDirectory
default hdlsrc, HDLSubsystem; checkhdl report
system_report.html and, with output, a 1xN struct array with
path/type/message/level at Error/Warning/Message levels;
hdlsetup(model) Solver=FixedStepDiscrete, FixedStep=auto,
AlgebraicLoopMsg=error, DefaultParameterBehavior=Inlined;
hdlset_param/hdlget_param (incl. 'all' cell),
hdlsaveparams nondefault params as hdlset_param calls,
hdlrestoreparams, hdldispmdlparams/hdldispblkparams;
hdlsetuptoolpath('ToolName',T,'ToolPath',P) returns the path;
importhdl(file) builds a Simulink model from Verilog/VHDL;
genhdltdb(Name=Value) exports a timing database.
Seeded fuzz (three seeds) against an independent pure-Python
reference for parameter state, save lines, check levels and
generated-file presence.  Twelve undocumented wrong-case
names rejected.  Deviations D1-D8 in fuzz678-fa.md; D1/D3/D4/D6/D7
pins closed at step 681 (ext_compat681.py), D2/D5
pins remain.
"""
import os
import random
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("makehdl makehdltb checkhdl importhdl hdlsetup "
         "hdlsetuptoolpath hdlsetuphlstoolpath hdlset_param "
         "hdlget_param hdlsaveparams hdlrestoreparams "
         "hdldispmdlparams hdldispblkparams hdlcleanup "
         "genhdltdb hdladvisor hdlcodeadvisor hdllib "
         "hdlcoder").split()
REJECTED = ("makeHDL makeHdlTb checkHDL importHDL hdlSetup "
            "hdlsetupToolPath hdlSet_param hdlgetParam "
            "hdlSaveParams hdlAdvisor hdlLib genHdlTdb").split()

# ---- independent pure-Python reference ----
MODEL_DEFAULTS = {
    "TargetLanguage": "VHDL", "TargetDirectory": "hdlsrc",
    "HDLSubsystem": "", "BlockGenerateLabel": "_gen",
    "OutputGenerateLabel": "outputgen",
    "OutputType": "Same as input data type",
    "MinimizeClockEnables": "off", "GeneratedModel": "on",
    "ResourceReport": "off", "OptimizationReport": "off",
    "ShareAdders": "off", "ShareMultipliers": "off",
    "AdderSharingMinimumBitwidth": 0,
    "MultiplierSharingMinimumBitwidth": 0,
    "SynthesisTool": "", "TargetPlatform": "",
    "CriticalPathEstimation": "off",
    "DefaultParameterBehavior": "Tunable",
}
BLOCK_DEFAULTS = {
    "Architecture": "default", "SharingFactor": 0,
    "OutputPipeline": 0, "InputPipeline": 0, "UseRAM": "auto",
    "ConstrainedOutputPipeline": 0,
    "DistributedPipelining": "off", "StreamingFactor": 0,
}
HDL_OK = {"Gain", "Constant", "Sum", "Product", "Math",
          "Inport", "Outport", "SubSystem", "Terminator",
          "Ground"}
HDL_WARN = {"Scope", "Sin"}
HDL_ERR = {"Integrator", "TransferFcn"}
BLOCK_TYPES = sorted(HDL_OK | HDL_WARN | HDL_ERR)


def ref_level(typ):
    if typ in HDL_ERR:
        return "Error"
    if typ in HDL_WARN:
        return "Warning"
    return None


def ref_save_lines(model, mstate, bstate):
    lines = []
    for p in sorted(mstate):
        v = mstate[p]
        lines.append(f"hdlset_param('{model}','{p}',{v!r});"
                     if isinstance(v, str) else
                     f"hdlset_param('{model}','{p}',{v});")
    for bpath in sorted(bstate):
        for p in sorted(bstate[bpath]):
            v = bstate[bpath][p]
            lines.append(
                f"hdlset_param('{bpath}','{p}',{v!r});"
                if isinstance(v, str) else
                f"hdlset_param('{bpath}','{p}',{v});")
    return lines


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestFuzz678(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 19)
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
        # official makehdl form: Verilog + TargetDirectory
        with tempfile.TemporaryDirectory() as td:
            e = env(
                "new_system('m678doc'); "
                "add_block('built-in/Gain','m678doc/G1'); "
                "add_block('built-in/Constant',"
                "'m678doc/C1'); "
                f"r=makehdl('m678doc','TargetLanguage',"
                f"'Verilog','TargetDirectory','{td}'); "
                "s=[strcmp(r.TargetLanguage,'Verilog') "
                "exist(r.File,'file')>0];")
            np.testing.assert_allclose(get(e).ravel(), [1, 1])
            with open(os.path.join(td, "m678doc.v"),
                      encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("module m678doc;", text)
            self.assertIn("assign C1_out", text)
            # checkhdl struct fields and Error level
            e = env(
                "new_system('m678doc2'); "
                "add_block('built-in/Integrator',"
                "'m678doc2/I1'); "
                f"o=checkhdl('m678doc2','TargetDirectory',"
                f"'{td}'); "
                "s=[numel(o) strcmp(o(1).level,'Error') "
                "strcmp(o(1).path,'m678doc2/I1')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1])
            # step 681 D4 documented contract: with output
            # no report; bare checkhdl writes
            # system_report.html
            self.assertFalse(os.path.exists(os.path.join(
                td, "m678doc2_report.html")))
            env("checkhdl('m678doc2','TargetDirectory',"
                f"'{td}'); s=1;")
            self.assertTrue(os.path.exists(os.path.join(
                td, "system_report.html")))
            # hdlget_param 'all' cell and SharingFactor
            # example from the official page
            e = env(
                "new_system('m678doc3'); "
                "add_block('built-in/Product',"
                "'m678doc3/P1'); "
                "hdlset_param('m678doc3/P1',"
                "'SharingFactor',2,'Architecture','Tree'); "
                "p=hdlget_param('m678doc3/P1','all'); "
                "s=[hdlget_param('m678doc3/P1',"
                "'SharingFactor') size(p,1)];")
            np.testing.assert_allclose(
                get(e).ravel(), [2, len(BLOCK_DEFAULTS)])
            # save / restore round trip through a real file
            fpath = os.path.join(td, "params.m")
            e = env(
                "new_system('m678doc4'); "
                "hdlset_param('m678doc4','TargetLanguage',"
                "'Verilog','ShareAdders','on'); "
                f"hdlsaveparams('m678doc4','{fpath}'); "
                "hdlset_param('m678doc4','TargetLanguage',"
                "'VHDL'); "
                f"n=hdlrestoreparams('m678doc4','{fpath}'); "
                "s=[n strcmp(hdlget_param('m678doc4',"
                "'TargetLanguage'),'Verilog')];")
            np.testing.assert_allclose(get(e).ravel(), [2, 1])
            # hdlsetup documented settings
            e = env("new_system('m678doc5'); "
                    "r=hdlsetup('m678doc5'); "
                    "s=[strcmp(r.Solver,"
                    "'FixedStepDiscrete') strcmp(r.FixedStep,"
                    "'auto') strcmp(hdlget_param('m678doc5',"
                    "'DefaultParameterBehavior'),"
                    "'Inlined')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 1, 1])
            # importhdl official comparator shape
            vpath = os.path.join(td, "comparator678.v")
            with open(vpath, "w", encoding="utf-8") as fh:
                fh.write("module comparator678 (clk, a, b);"
                         " input clk; input [1:0] a;"
                         " output reg [1:0] b;"
                         " always@(posedge clk) b <= a + 1;"
                         " endmodule\n")
            e = env(f"r=importhdl('{vpath}'); "
                    "s=[strcmp(r.Model,'comparator678') "
                    "numel(find_system('comparator678'))];")
            np.testing.assert_allclose(get(e).ravel(), [1, 4])

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        with tempfile.TemporaryDirectory() as td:
            for seed in (678, 1678, 2678):
                rng = random.Random(seed)
                for case in range(120):
                    model = f"fz678_{seed}_{case}"
                    nblk = rng.randint(1, 8)
                    types = [rng.choice(BLOCK_TYPES)
                             for _ in range(nblk)]
                    src = [f"new_system('{model}');"]
                    for i, typ in enumerate(types):
                        src.append(
                            f"add_block('built-in/{typ}',"
                            f"'{model}/B{i}');")
                    # random model params
                    mstate = {}
                    for p, vals in (
                            ("TargetLanguage",
                             ["VHDL", "Verilog"]),
                            ("ShareAdders", ["on", "off"]),
                            ("ResourceReport", ["on", "off"]),
                            ("AdderSharingMinimumBitwidth",
                             [0, 4, 16])):
                        if rng.random() < 0.7:
                            v = rng.choice(vals)
                            src.append(
                                f"hdlset_param('{model}',"
                                f"'{p}',{v!r});"
                                if isinstance(v, str) else
                                f"hdlset_param('{model}',"
                                f"'{p}',{v});")
                            if v != MODEL_DEFAULTS[p]:
                                mstate[p] = v
                            else:
                                mstate.pop(p, None)
                    # random block params
                    bstate = {}
                    for i in range(nblk):
                        for p, vals in (
                                ("SharingFactor", [0, 1, 2, 4]),
                                ("OutputPipeline", [0, 1, 3]),
                                ("UseRAM",
                                 ["auto", "on", "off"])):
                            if rng.random() < 0.5:
                                v = rng.choice(vals)
                                bpath = f"{model}/B{i}"
                                src.append(
                                    f"hdlset_param('{bpath}',"
                                    f"'{p}',{v!r});"
                                    if isinstance(v, str)
                                    else
                                    f"hdlset_param('{bpath}',"
                                    f"'{p}',{v});")
                                if v != BLOCK_DEFAULTS[p]:
                                    bstate.setdefault(
                                        bpath, {})[p] = v
                                elif bpath in bstate:
                                    bstate[bpath].pop(p, None)
                    bstate = {k: v for k, v in bstate.items()
                              if v}
                    src.append(f"c=hdlsaveparams('{model}');")
                    src.append(
                        f"o=checkhdl('{model}',"
                        f"'TargetDirectory','{td}');")
                    e = env(" ".join(src))
                    cases += 1
                    # save lines vs reference
                    got = [row[0] for row in e["c"].data
                           if row]
                    want = ref_save_lines(model, mstate,
                                          bstate)
                    elements += len(want)
                    if got != want:
                        mismatches += 1
                    # check entries vs reference
                    want_e = [(f"{model}/B{i}",
                               ref_level(t))
                              for i, t in enumerate(types)
                              if ref_level(t)]
                    got_e = [(d["path"], d["level"])
                             for row in e["o"].data
                             for d in row]
                    elements += len(types)
                    if got_e != want_e:
                        mismatches += 1
                    # makehdl: succeeds iff no Error block
                    has_err = any(t in HDL_ERR for t in types)
                    lang = mstate.get("TargetLanguage",
                                      "VHDL")
                    ext = ".vhd" if lang == "VHDL" else ".v"
                    try:
                        env(f"r=makehdl('{model}',"
                            f"'TargetDirectory','{td}');")
                        made = True
                    except Exception:
                        made = False
                    elements += 1
                    if made == has_err:
                        mismatches += 1
                    if made:
                        fpath = os.path.join(td, model + ext)
                        with open(fpath,
                                  encoding="utf-8") as fh:
                            text = fh.read()
                        elements += nblk
                        for i in range(nblk):
                            if f"B{i}" not in text:
                                mismatches += 1
                    env(f"bdclose('{model}');")
        print(f"fuzz678 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D2/D5 pins remain after step 681 ----

    @unittest.expectedFailure
    def test_d2_makehdl_no_output(self):
        with tempfile.TemporaryDirectory() as td:
            e = env("new_system('m678d2'); "
                    "add_block('built-in/Gain','m678d2/G1'); "
                    f"r=makehdl('m678d2',"
                    f"'TargetDirectory','{td}'); "
                    "s=isempty(r);")
            np.testing.assert_allclose(get(e).ravel(), [1])



    @unittest.expectedFailure
    def test_d5_saveparams_no_return(self):
        e = env("new_system('m678d5'); "
                "hdlset_param('m678d5','TargetLanguage',"
                "'Verilog'); c=hdlsaveparams('m678d5'); "
                "s=isempty(c);")
        np.testing.assert_allclose(get(e).ravel(), [1])




if __name__ == "__main__":
    unittest.main()
