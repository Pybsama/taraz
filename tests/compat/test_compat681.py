#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 681 HDL Coder compat.

D1-D8 of step 678 (fuzz678-fa.md) addressed in
ext_compat681.py: 13 overrides, 0 new names, mr.py
untouched.  Witnesses are documented MathWorks contracts:
entity/module ports (clk/reset/clk_enable plus Inport and
Outport ports) with synthesizable Constant/Gain/Sum/Product
assignments from model lines and a clocked test bench,
bare-statement makehdl without ans, TargetFrequency and
clock/reset port-name parameters through the full
set/get/all/disp/save/restore cycle, checkhdl with output
writing no report and bare checkhdl writing
system_report.html, hdlrestoreparams rejecting unknown
lines, hdlsetuptoolpath rejecting a nonexistent path and
prepending PATH, importhdl inferring Sum/Product/Counter
blocks, genhdltdb writing a real MAT file, and hdlcleanup
clearing the overlay state.  One expectedFailure pin per
defect for the unverified remainder.  The step-678 fuzz
basket still reports mismatches=0; its D1/D3/D4/D6/D7 pins
were removed, D2/D5 pins stay, and its checkhdl report
assertion follows the documented contract.
"""
import os
import tempfile
import unittest

import numpy as np

import mr

OVERRIDES = ("makehdl makehdltb checkhdl hdlset_param "
             "hdlget_param hdlsaveparams hdlrestoreparams "
             "hdldispmdlparams hdlsetuptoolpath "
             "hdlsetuphlstoolpath importhdl genhdltdb "
             "hdlcleanup").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def build_io(model, td, lang="VHDL"):
    return env(
        f"new_system('{model}'); "
        f"add_block('built-in/Inport','{model}/In1'); "
        f"add_block('built-in/Gain','{model}/G1'); "
        f"add_block('built-in/Outport','{model}/Out1'); "
        f"set_param('{model}/G1','Gain','2'); "
        f"add_line('{model}','In1/1','G1/1'); "
        f"add_line('{model}','G1/1','Out1/1'); "
        f"r=makehdl('{model}','TargetLanguage','{lang}',"
        f"'TargetDirectory','{td}'); s=1;")


class TestCompat681(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 13)
        for n in OVERRIDES:
            self.assertIn(n, mr.BUILTINS, n)

    def test_help_examples_run(self):
        for n in OVERRIDES:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ----- D1: ports and synthesizable subset -----
    def test_d1_vhdl_ports_and_gain(self):
        with tempfile.TemporaryDirectory() as td:
            build_io("g681vhdl", td)
            with open(os.path.join(td, "g681vhdl.vhd"),
                      encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("port ( clk : in std_logic;", text)
            self.assertIn("reset : in std_logic", text)
            self.assertIn("clk_enable : in std_logic", text)
            self.assertIn("In1 : in std_logic_vector", text)
            self.assertIn("Out1 : out std_logic_vector", text)
            self.assertIn("signed(In1_out) * 2", text)
            self.assertIn("Out1 <= G1_out;", text)

    def test_d1_verilog_ports_sum_and_tb(self):
        with tempfile.TemporaryDirectory() as td:
            env("new_system('g681vlog'); "
                "add_block('built-in/Inport','g681vlog/A'); "
                "add_block('built-in/Inport','g681vlog/B'); "
                "add_block('built-in/Sum','g681vlog/S1'); "
                "add_block('built-in/Outport',"
                "'g681vlog/Y'); "
                "add_line('g681vlog','A/1','S1/1'); "
                "add_line('g681vlog','B/1','S1/2'); "
                "add_line('g681vlog','S1/1','Y/1'); "
                f"r=makehdl('g681vlog','TargetLanguage',"
                f"'Verilog','TargetDirectory','{td}'); "
                f"t=makehdltb('g681vlog','TargetDirectory',"
                f"'{td}'); s=1;")
            with open(os.path.join(td, "g681vlog.v"),
                      encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("module g681vlog (clk, reset, "
                          "clk_enable, A, B, Y);", text)
            self.assertIn("assign S1_out = A_out + B_out;",
                          text)
            with open(os.path.join(td, "g681vlog_tb.v"),
                      encoding="utf-8") as fh:
                tb = fh.read()
            self.assertIn("always #5 clk = ~clk;", tb)
            self.assertIn("g681vlog dut_inst", tb)

    @unittest.expectedFailure
    def test_d1_pin_fractional_gain_synthesized(self):
        # Non-integer gain and type inference are not
        # synthesized; the assignment is a comment only.
        with tempfile.TemporaryDirectory() as td:
            env("new_system('g681frac'); "
                "add_block('built-in/Inport','g681frac/In1');"
                " add_block('built-in/Gain','g681frac/G1'); "
                "add_block('built-in/Outport',"
                "'g681frac/Out1'); "
                "set_param('g681frac/G1','Gain','2.5'); "
                "add_line('g681frac','In1/1','G1/1'); "
                "add_line('g681frac','G1/1','Out1/1'); "
                f"r=makehdl('g681frac','TargetDirectory',"
                f"'{td}'); s=1;")
            with open(os.path.join(td, "g681frac.vhd"),
                      encoding="utf-8") as fh:
                self.assertIn("G1_out <=", fh.read())

    # ----- D2: bare statement, struct/GUI pinned -----
    def test_d2_bare_makehdl_no_ans(self):
        with tempfile.TemporaryDirectory() as td:
            e = env("new_system('g681bare'); "
                    "add_block('built-in/Gain','g681bare/G1');"
                    f" makehdl('g681bare','TargetDirectory',"
                    f"'{td}'); s=1;")
            self.assertNotIn("ans", e)
            self.assertTrue(os.path.exists(
                os.path.join(td, "g681bare.vhd")))

    @unittest.expectedFailure
    def test_d2_pin_makehdl_no_output(self):
        with tempfile.TemporaryDirectory() as td:
            e = env("new_system('g681d2'); "
                    "add_block('built-in/Gain','g681d2/G1'); "
                    f"r=makehdl('g681d2','TargetDirectory',"
                    f"'{td}'); s=isempty(r);")
            np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D3: documented model parameters -----
    def test_d3_target_frequency_and_port_names(self):
        e = env("new_system('g681d3'); "
                "hdlset_param('g681d3','TargetFrequency',100,"
                "'ClockInputPort','clk_in',"
                "'ResetAssertedLevel','low'); "
                "s=[hdlget_param('g681d3','TargetFrequency') "
                "strcmp(hdlget_param('g681d3',"
                "'ClockInputPort'),'clk_in') "
                "strcmp(hdlget_param('g681d3',"
                "'ResetAssertedLevel'),'Low') "
                "strcmp(hdlget_param('g681d3',"
                "'ResetInputPort'),'reset')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [100, 1, 1, 1])
        e = env("c=hdlget_param('g681d3','all'); "
                "d=hdldispmdlparams('g681d3'); "
                "s=[size(c,1) size(d,1)];")
        # 18 step-678 model params + 5 overlay; 3 nondefault
        np.testing.assert_allclose(get(e).ravel(), [23, 3])
        with self.assertRaises(Exception):
            env("hdlset_param('g681d3','TargetFrequency',"
                "-1); s=1;")
        with self.assertRaises(Exception):
            env("hdlset_param('g681d3','ResetAssertedLevel',"
                "'Middle'); s=1;")

    def test_d3_save_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            fpath = os.path.join(td, "params.m")
            e = env("new_system('g681d3r'); "
                    "hdlset_param('g681d3r',"
                    "'TargetFrequency',100,"
                    "'TargetLanguage','Verilog'); "
                    f"hdlsaveparams('g681d3r','{fpath}'); "
                    "hdlset_param('g681d3r',"
                    "'TargetFrequency',0); "
                    f"n=hdlrestoreparams('g681d3r',"
                    f"'{fpath}'); "
                    "s=[n hdlget_param('g681d3r',"
                    "'TargetFrequency')];")
            np.testing.assert_allclose(get(e).ravel(),
                                       [2, 100])

    @unittest.expectedFailure
    def test_d3_pin_catalogue_remainder(self):
        # TargetFrequency default is a labelled guess (0);
        # the full documented catalogue is not implemented.
        e = env("new_system('g681d3p'); "
                "s=hdlget_param('g681d3p',"
                "'GenerateHDLTestBench');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D4: checkhdl report contract -----
    def test_d4_output_no_report_bare_report(self):
        with tempfile.TemporaryDirectory() as td:
            e = env("new_system('g681d4'); "
                    "add_block('built-in/Integrator',"
                    "'g681d4/I1'); "
                    f"o=checkhdl('g681d4','TargetDirectory',"
                    f"'{td}'); s=numel(o);")
            np.testing.assert_allclose(get(e).ravel(), [1])
            self.assertEqual(os.listdir(td), [])
            env(f"checkhdl('g681d4','TargetDirectory',"
                f"'{td}'); s=1;")
            self.assertEqual(os.listdir(td),
                             ["system_report.html"])

    @unittest.expectedFailure
    def test_d4_pin_support_levels_subset(self):
        # Delay is HDL-supported in MATLAB; this engine has
        # no support entry and reports Message.
        with tempfile.TemporaryDirectory() as td:
            e = env("new_system('g681d4p'); "
                    "add_block('built-in/Delay',"
                    "'g681d4p/D1'); "
                    f"o=checkhdl('g681d4p','TargetDirectory',"
                    f"'{td}'); s=numel(o);")
            np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D5: restore strictness -----
    def test_d5_restore_unknown_line_errors(self):
        with tempfile.TemporaryDirectory() as td:
            fpath = os.path.join(td, "bad.m")
            with open(fpath, "w", encoding="utf-8") as fh:
                fh.write("% comment\n"
                         "disp('hello');\n")
            env("new_system('g681d5'); s=1;")
            with self.assertRaises(Exception):
                env(f"s=hdlrestoreparams('g681d5',"
                    f"'{fpath}');")

    @unittest.expectedFailure
    def test_d5_pin_saveparams_no_return(self):
        e = env("new_system('g681d5p'); "
                "hdlset_param('g681d5p','TargetLanguage',"
                "'Verilog'); c=hdlsaveparams('g681d5p'); "
                "s=isempty(c);")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D6: tool path -----
    def test_d6_toolpath_must_exist_and_path(self):
        with self.assertRaises(Exception):
            env("s=hdlsetuptoolpath('ToolName',"
                "'Xilinx Vivado','ToolPath',"
                "'/nonexistent681/vivado');")
        with tempfile.TemporaryDirectory() as td:
            e = env("s=strcmp(hdlsetuptoolpath('ToolName',"
                    f"'Xilinx Vivado','ToolPath','{td}'),"
                    f"'{td}');")
            np.testing.assert_allclose(get(e).ravel(), [1])
            self.assertIn(td, os.environ["PATH"].split(
                os.pathsep))

    @unittest.expectedFailure
    def test_d6_pin_tool_binary_verified(self):
        # An existing but empty directory is accepted; the
        # tool binary inside is not verified.
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(Exception):
                env("s=hdlsetuptoolpath('ToolName',"
                    f"'Xilinx Vivado','ToolPath','{td}');")

    # ----- D7: importhdl operators, genhdltdb MAT -----
    def test_d7_importhdl_infers_operators(self):
        with tempfile.TemporaryDirectory() as td:
            vpath = os.path.join(td, "adder681.v")
            with open(vpath, "w", encoding="utf-8") as fh:
                fh.write("module adder681 (a, b, y);"
                         " input a; input b; output y;"
                         " assign y = a + b; endmodule\n")
            e = env(f"r=importhdl('{vpath}'); "
                    "s=numel(find_system('adder681'));")
            np.testing.assert_allclose(get(e).ravel(), [5])
            vpath = os.path.join(td, "mul681.v")
            with open(vpath, "w", encoding="utf-8") as fh:
                fh.write("module mul681 (a, b, y);"
                         " input a; input b; output y;"
                         " assign y = a * b; endmodule\n")
            e = env(f"r=importhdl('{vpath}'); "
                    "s=numel(find_system('mul681'));")
            np.testing.assert_allclose(get(e).ravel(), [5])

    def test_d7_genhdltdb_real_mat(self):
        from scipy.io import loadmat
        with tempfile.TemporaryDirectory() as td:
            e = env("r=genhdltdb('SynthesisDevicePart',"
                    "'xa7a35t','TimingDatabaseDirectory',"
                    f"'{td}'); s=exist(r.File,'file')>0; "
                    "f=r.File;")
            np.testing.assert_allclose(get(e).ravel(), [1])
            data = loadmat(e["f"])
            self.assertIn("family", data)

    @unittest.expectedFailure
    def test_d7_pin_timing_characterization(self):
        from scipy.io import loadmat
        with tempfile.TemporaryDirectory() as td:
            e = env("r=genhdltdb('SynthesisDevicePart',"
                    "'xa7a35t','TimingDatabaseDirectory',"
                    f"'{td}'); s=1; f=r.File;")
            data = loadmat(e["f"])
            self.assertIn("timing", data)

    # ----- D8: cleanup overlay, dotted names pinned -----
    def test_d8_cleanup_clears_overlay(self):
        e = env("new_system('g681d8'); "
                "hdlset_param('g681d8','TargetFrequency',"
                "100); n=hdlcleanup(); "
                "s=[n>=1 hdlget_param('g681d8',"
                "'TargetFrequency')];")
        np.testing.assert_allclose(get(e).ravel(), [1, 0])

    @unittest.expectedFailure
    def test_d8_pin_dotted_names(self):
        # Engine boundary: dotted names do not reach
        # BUILTINS (coder.config, coder.hdl.*).
        self.assertIn("coder.config", mr.BUILTINS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
