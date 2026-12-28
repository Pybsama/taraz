#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for partial name matching of arguments-block name-value
arguments (Plan-2 step 153), the remainder left by step 141.

MathWorks, "Validate Name-Value Arguments"
(https://in.mathworks.com/help/matlab/matlab_prog/validate-name-value-arguments.html):
"Name-value arguments support partial name matching when there is
no ambiguity. For example, a function that defines LineWidth and
LineStyle as its two name-value arguments accepts LineW and
LineS, but using Line results in an error." The same page's
"Robust Handling" section adds that an optional text positional
does not shield a partial name: mySignal("Mag","coulomb") parses
"Mag" as the Magnifier name-value argument (and errors on the
value), while a required text positional is never parsed as a
name-value argument.

Before this step Taraz matched option names exactly only, so
every unambiguous-prefix call below died with "unknown option"
(or, with defaulted positionals, swallowed the name into the
first omitted positional).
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
        "  opts.LineStyle char = '-'\n"
        "  opts.Add double = 0\n"
        " end\n"
        " y = X * Y + opts.LineWidth + opts.Add;\n"
        "end\n")

EXACT = ("function y = h(opts)\n"
         " arguments\n"
         "  opts.Line double = 1\n"
         "  opts.LineWidth double = 2\n"
         " end\n"
         " y = opts.Line * 100 + opts.LineWidth;\n"
         "end\n")

REQUIRED = ("function y = f(X, Y, opts)\n"
            " arguments\n"
            "  X double\n"
            "  Y double = 4\n"
            "  opts.LineWidth double = 1\n"
            "  opts.LineStyle char = '-'\n"
            " end\n"
            " y = X * Y + opts.LineWidth;\n"
            "end\n")

# MathWorks mySignal shape: optional text positionals + one
# name-value argument whose name a text value can prefix.
SIGNAL = ("function y = sig(tag, unit, opts)\n"
          " arguments\n"
          "  tag char = '0'\n"
          "  unit char = 'ampere'\n"
          "  opts.Magnifier double = 1\n"
          " end\n"
          " y = sprintf('%s|%s|%d', tag, unit, opts.Magnifier);\n"
          "end\n")

SIGNAL_REQ = ("function y = sig(tag, unit, opts)\n"
              " arguments\n"
              "  tag char\n"
              "  unit char = 'ampere'\n"
              "  opts.Magnifier double = 1\n"
              " end\n"
              " y = sprintf('%s|%s|%d', tag, unit, opts.Magnifier);\n"
              "end\n")


class TestPartialMatch153(unittest.TestCase):
    # ---- unambiguous prefixes, both call syntaxes
    def test_prefix_after_full_positional(self):
        self.assertEqual(scalar(RECT + "r = rect(5, 6, LineW=2);"), 32)

    def test_prefix_comma_pair(self):
        self.assertEqual(
            scalar(RECT + "r = rect(5, 6, 'LineW', 2);"), 32)

    def test_prefix_string_option(self):
        fn = RECT.replace("y = X * Y + opts.LineWidth + opts.Add;",
                          "y = opts.LineStyle;")
        self.assertEqual(text(fn + "r = rect(5, 6, LineS=':');"), ":")

    def test_prefix_name_value_only_defaulted_positionals(self):
        self.assertEqual(scalar(RECT + "r = rect(LineW=2);"), 14)
        self.assertEqual(scalar(RECT + "r = rect('LineW', 2);"), 14)

    def test_prefix_partial_positional(self):
        self.assertEqual(scalar(RECT + "r = rect(5, LineW=2);"), 22)

    def test_two_prefixes(self):
        self.assertEqual(
            scalar(RECT + "r = rect(LineW=2, Ad=10);"), 24)

    # ---- ambiguity and non-matches still error
    def test_ambiguous_prefix_errors(self):
        with self.assertRaises(EvalError) as cm:
            run_source(RECT + "r = rect(5, 6, Line=2);")
        self.assertIn("Line", str(cm.exception))

    def test_ambiguous_prefix_name_value_only(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(Line=2);")

    def test_substring_is_not_a_prefix(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(5, 6, Width=2);")

    def test_unknown_still_errors(self):
        with self.assertRaises(EvalError) as cm:
            run_source(RECT + "r = rect(5, 6, Nope=2);")
        self.assertIn("Nope", str(cm.exception))

    def test_empty_name_errors(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(5, 6, '', 2);")

    # ---- exact name wins over being another name's prefix
    def test_exact_wins_over_prefix(self):
        self.assertEqual(scalar(EXACT + "r = h(Line=10);"), 1002)
        self.assertEqual(scalar(EXACT + "r = h(LineW=10);"), 110)
        with self.assertRaises(EvalError):
            run_source(EXACT + "r = h(Lin=10);")

    # ---- repetition: last wins across partial/full forms
    def test_repeat_partial_then_full_last_wins(self):
        self.assertEqual(
            scalar(RECT + "r = rect(LineW=2, LineWidth=3);"), 15)
        self.assertEqual(
            scalar(RECT + "r = rect(LineWidth=3, LineW=2);"), 14)

    # ---- required positionals
    def test_prefix_after_required(self):
        self.assertEqual(scalar(REQUIRED + "r = f(5, LineW=2);"), 22)

    def test_prefix_does_not_fill_required(self):
        with self.assertRaises(EvalError) as cm:
            run_source(REQUIRED + "r = f(LineW=2);")
        self.assertIn("X", str(cm.exception))

    # ---- optional text positional does not shield a partial name
    def test_optional_text_positional_partial_name(self):
        self.assertEqual(text(SIGNAL + "r = sig('Mag', 5);"),
                         "0|ampere|5")

    def test_optional_text_positional_bad_value_errors(self):
        with self.assertRaises(EvalError):
            run_source(SIGNAL + "r = sig('Mag', 'coulomb');")

    def test_required_text_positional_not_a_name(self):
        self.assertEqual(
            text(SIGNAL_REQ + "r = sig('Mag', 'coulomb');"),
            "Mag|coulomb|1")
        self.assertEqual(
            text(SIGNAL_REQ + "r = sig('Magnifier', 'coulomb');"),
            "Magnifier|coulomb|1")

    def test_plain_text_positionals_unaffected(self):
        self.assertEqual(text(SIGNAL + "r = sig('abc', 'volt');"),
                         "abc|volt|1")
        self.assertEqual(text(SIGNAL + "r = sig(Magnifier=7);"),
                         "0|ampere|7")

    # ---- validation still applies through a prefix
    def test_prefix_value_still_validated(self):
        with self.assertRaises(EvalError):
            run_source(RECT + "r = rect(5, 6, LineW='x');")


if __name__ == "__main__":
    unittest.main(verbosity=2)
