#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for arguments-block closing with defaulted positionals
(Plan-2 step 141), the defect left open by step 137.

MathWorks, "arguments" / Function Argument Validation: specifying
a default value makes a positional argument optional, and
name-value arguments are declared as opts.field entries. So a
function whose positional arguments all have defaults must close
under every call shape that omits some or all of them:

    rect()                       all defaults
    rect(5)                      one positional, rest default
    rect(LineWidth=2)            name-value only
    rect('LineWidth', 2)         same, comma-pair form
    rect(5, LineWidth=2)         partial positional + name-value

Before this step _apply_arguments always filled every plain
positional first, so the name of the first pair landed in the
first omitted positional: rect(LineWidth=2) died with
"input X must be double, char given" (and rect(5, LineWidth=2)
likewise in Y). The name-value section now starts at the first
argument that names a declared option (or is an options struct),
and omitted positionals take their defaults; a required
positional still errors when only name-value arguments arrive.
"""
import unittest

from mr import EvalError, run_source


def scalar(src, var="r"):
    return float(run_source(src).env[var].ravel()[0])


def text(src, var="r"):
    return run_source(src).env[var]


RECT = ("function y = rect(X, Y, opts)\n"
        " arguments\n"
        "  X double = 3\n"
        "  Y double = 4\n"
        "  opts.LineWidth double = 1\n"
        "  opts.Add double = 0\n"
        " end\n"
        " y = X * Y + opts.LineWidth + opts.Add;\n"
        "end\n")

REQUIRED = ("function y = f(X, Y, opts)\n"
            " arguments\n"
            "  X double\n"
            "  Y double = 4\n"
            "  opts.LineWidth double = 1\n"
            " end\n"
            " y = X * Y + opts.LineWidth;\n"
            "end\n")

CHARPOS = ("function y = g(shape, opts)\n"
           " arguments\n"
           "  shape char = 'rect'\n"
           "  opts.Mode double = 1\n"
           " end\n"
           " y = sprintf('%s:%d', shape, opts.Mode);\n"
           "end\n")


class TestArguments141(unittest.TestCase):
    # ---- call shapes that already closed before the fix
    def test_zero_args_all_defaults(self):
        self.assertEqual(scalar(RECT + "r = rect();"), 13)

    def test_partial_positional_defaults(self):
        self.assertEqual(scalar(RECT + "r = rect(5);"), 21)
        self.assertEqual(scalar(RECT + "r = rect(5, 6);"), 31)

    def test_full_positional_plus_option(self):
        self.assertEqual(scalar(RECT + "r = rect(5, 6, LineWidth=2);"),
                         32)

    # ---- the step-137 defect: name-value with omitted positionals
    def test_name_value_only(self):
        self.assertEqual(scalar(RECT + "r = rect(LineWidth=2);"), 14)

    def test_comma_pair_only(self):
        self.assertEqual(scalar(RECT + "r = rect('LineWidth', 2);"), 14)

    def test_partial_positional_plus_name_value(self):
        self.assertEqual(scalar(RECT + "r = rect(5, LineWidth=2);"), 22)
        self.assertEqual(scalar(RECT + "r = rect(5, 'LineWidth', 2);"),
                         22)

    def test_multiple_options_only(self):
        self.assertEqual(
            scalar(RECT + "r = rect(LineWidth=2, Add=10);"), 24)
        self.assertEqual(scalar(RECT + "r = rect(5, Add=10);"), 31)

    def test_duplicate_option_last_wins_name_value_only(self):
        self.assertEqual(
            scalar(RECT + "r = rect(LineWidth=2, LineWidth=3);"), 15)

    def test_options_struct_with_omitted_positionals(self):
        self.assertEqual(
            scalar(RECT + "r = rect(struct('LineWidth', 2));"), 14)
        self.assertEqual(
            scalar(RECT + "r = rect(5, struct('LineWidth', 2));"), 22)

    def test_default_expression_uses_earlier_positional(self):
        fn = ("function y = h(X, Y, opts)\n"
              " arguments\n"
              "  X double = 3\n"
              "  Y double = X * 2\n"
              "  opts.LineWidth double = 1\n"
              " end\n"
              " y = X * Y + opts.LineWidth;\n"
              "end\n")
        self.assertEqual(scalar(fn + "r = h(LineWidth=2);"), 20)
        self.assertEqual(scalar(fn + "r = h(5, LineWidth=2);"), 52)

    # ---- required positionals still required
    def test_required_then_defaulted_plus_option(self):
        self.assertEqual(scalar(REQUIRED + "r = f(5, LineWidth=2);"), 22)

    def test_name_value_only_does_not_fill_required(self):
        with self.assertRaises(EvalError) as cm:
            run_source(REQUIRED + "r = f(LineWidth=2);")
        self.assertIn("X", str(cm.exception))

    def test_required_missing_no_args(self):
        with self.assertRaises(EvalError):
            run_source(REQUIRED + "r = f();")

    # ---- unknown options are named as such, not swallowed
    def test_unknown_option_only(self):
        with self.assertRaises(EvalError) as cm:
            run_source(RECT + "r = rect(Nope=2);")
        self.assertIn("Nope", str(cm.exception))

    def test_unknown_option_after_partial_positional(self):
        with self.assertRaises(EvalError) as cm:
            run_source(RECT + "r = rect(5, Nope=2);")
        self.assertIn("Nope", str(cm.exception))

    # ---- text positional is not mistaken for an option name
    def test_char_positional_preserved(self):
        self.assertEqual(text(CHARPOS + "r = g('circle');"), "circle:1")
        self.assertEqual(text(CHARPOS + "r = g();"), "rect:1")
        self.assertEqual(text(CHARPOS + "r = g('circle', Mode=3);"),
                         "circle:3")

    def test_char_positional_omitted_for_option(self):
        self.assertEqual(text(CHARPOS + "r = g(Mode=2);"), "rect:2")

    # ---- validation and arity errors still fire
    def test_option_value_still_validated(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(LineWidth='x');")

    def test_positional_still_validated(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect('x');")

    def test_too_many_positionals(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(1, 2, 3);")

    def test_option_name_without_value(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect('LineWidth');")


if __name__ == "__main__":
    unittest.main(verbosity=2)
