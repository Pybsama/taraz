#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for MATLAB name=value function-call syntax (Plan-2 step 137).

Since R2021a MATLAB passes name-value arguments either as
f('Name', value) or f(Name=value); the two forms deliver the same
'Name', value pair to the callee (MathWorks, "Name=Value in
Function Calls"). Before this step every name=value call died in
the parser: f = @(a,b) a+b; f(a=1,b=2) raised
ParseError "expected ')', got '='".

Semantics pinned here, following MathWorks:
- Name=value is exactly the pair 'Name', value: builtins that take
  name-value pairs, varargin functions (nargin counts each pair as
  two inputs), and arguments-block opts.field options all see the
  pair form unchanged.
- It does NOT bind positional parameters: f(a=1) to a plain
  f(a) (or @(a,b) a+b) is an error, as in MATLAB, where
  name-value arguments exist only where the callee declares or
  collects them.
- name=value arguments come after positional and after
  comma-separated name,value pairs; a positional or comma pair
  after a name=value argument is a parse error.
- A repeated name is not an error; the last value wins
  (arguments-block rule).
- name=value is call syntax only: indexing A(i=1) and cell
  contents C{i=1} stay errors, and f(Name=1) never assigns Name.
"""
import unittest

import numpy as np

from mr import EvalError, ParseError, run_source


def env(src):
    return run_source(src).env


def scalar(src, var="r"):
    return float(env(src)[var].ravel()[0])


def cell_items(src, var="r"):
    return env(src)[var].flat_column_major()


VARARGIN_FN = ("function y = g(varargin)\n y = varargin;\nend\n")
RECT_FN = ("function y = rect(X, Y, opts)\n"
           " arguments\n"
           "  X double\n"
           "  Y double\n"
           "  opts.LineWidth double = 1\n"
           " end\n"
           " y = X * Y + opts.LineWidth;\n"
           "end\n")


class TestNameValue137(unittest.TestCase):
    # ---- builtins that already accept 'Name', value pairs
    def test_movmean_endpoints(self):
        got = env("r = movmean([1 2 3 4], 3, Endpoints='discard');")["r"]
        want = env("r = movmean([1 2 3 4], 3, 'Endpoints', 'discard');")["r"]
        self.assertTrue(np.allclose(got, [[2, 3]]))
        self.assertTrue(np.allclose(got, want))

    def test_sort_missing_placement(self):
        got = env("r = sort([3 NaN 1], MissingPlacement='first');")["r"]
        self.assertTrue(np.isnan(got[0, 0]))
        self.assertTrue(np.allclose(got[0, 1:], [1, 3]))

    def test_optimoptions_string_value(self):
        opts = env("o = optimoptions('fmincon', Display='iter');")["o"]
        self.assertEqual(opts.data[0][0]["Display"], "iter")
        # a string value reaches the callee exactly as the
        # comma-separated pair form delivers it
        named = env('o = optimoptions(\'fmincon\', Display="iter");')["o"]
        comma = env('o = optimoptions(\'fmincon\', \'Display\', '
                    '"iter");')["o"]
        self.assertEqual(repr(named.data[0][0]["Display"]),
                         repr(comma.data[0][0]["Display"]))

    def test_table_variable_names(self):
        t = env("t = table([1;2], [3;4], "
                "VariableNames={'a', 'b'});")["t"]
        self.assertEqual(list(t.names), ["a", "b"])

    # ---- user functions: varargin pairs and arguments options
    def test_varargin_receives_pairs(self):
        items = cell_items(VARARGIN_FN + "r = g(Name=1, Other=2);")
        self.assertEqual(items[0], "Name")
        self.assertEqual(float(items[1].ravel()[0]), 1)
        self.assertEqual(items[2], "Other")
        self.assertEqual(float(items[3].ravel()[0]), 2)

    def test_pair_form_equivalence(self):
        named = cell_items(VARARGIN_FN + "r = g(Name=1, Other='x');")
        comma = cell_items(VARARGIN_FN + "r = g('Name', 1, 'Other', 'x');")
        self.assertEqual(named[0], comma[0])
        self.assertEqual(float(named[1].ravel()[0]),
                         float(comma[1].ravel()[0]))
        self.assertEqual(named[2:], comma[2:])

    def test_nargin_counts_pair_as_two(self):
        src = ("function y = g(varargin)\n y = nargin;\nend\n"
               "r = g(Name=1, Other=2);")
        self.assertEqual(scalar(src), 4)

    def test_arguments_block_option(self):
        self.assertEqual(scalar(RECT_FN + "r = rect(4, 5, LineWidth=2);"),
                         22)
        self.assertEqual(scalar(RECT_FN + "r = rect(4, 5);"), 21)

    def test_arguments_duplicate_last_wins(self):
        src = RECT_FN + "r = rect(4, 5, LineWidth=2, LineWidth=3);"
        self.assertEqual(scalar(src), 23)

    def test_arguments_unknown_option_errors(self):
        with self.assertRaises(EvalError):
            run_source(RECT_FN + "r = rect(4, 5, Nope=2);")

    def test_anonymous_varargin(self):
        items = cell_items("f = @(varargin) varargin; r = f(Name=1);")
        self.assertEqual(items[0], "Name")
        self.assertEqual(float(items[1].ravel()[0]), 1)

    def test_method_call(self):
        src = ("classdef Pt\n"
               " properties\n  x\n end\n"
               " methods\n"
               "  function obj = Pt(v)\n   obj.x = v;\n  end\n"
               "  function y = scale(obj, varargin)\n"
               "   y = varargin;\n  end\n"
               " end\n"
               "end\n"
               "p = Pt(3); r = p.scale(Name=1);")
        items = cell_items(src)
        self.assertEqual(items[0], "Name")
        self.assertEqual(float(items[1].ravel()[0]), 1)

    # ---- values: expressions, nesting, text, ranges
    def test_expression_and_nested_values(self):
        src = (VARARGIN_FN +
               "r = g(Sum=sum([1 2 3]), Vec=[1 2], Txt='hi', "
               "Rng=1:3, Inner=movmean([1 2 3 4], 3, "
               "Endpoints='discard'));")
        items = cell_items(src)
        self.assertEqual(items[0], "Sum")
        self.assertEqual(float(items[1].ravel()[0]), 6)
        self.assertTrue(np.allclose(items[3], [[1, 2]]))
        self.assertEqual(items[5], "hi")
        self.assertTrue(np.allclose(items[7], [[1, 2, 3]]))
        self.assertTrue(np.allclose(items[9], [[2, 3]]))

    def test_value_may_be_comparison(self):
        items = cell_items(VARARGIN_FN + "r = g(Flag=1==1);")
        self.assertEqual(items[0], "Flag")
        self.assertTrue(bool(items[1].ravel()[0]))

    def test_name_is_not_assigned(self):
        e = env(VARARGIN_FN + "Name = 99; r = g(Name=1);")
        self.assertEqual(float(e["Name"].ravel()[0]), 99)

    # ---- MATLAB limits: no positional binding, order, indexing
    def test_plain_function_positional_not_bound(self):
        src = ("function y = f(a, b)\n y = a + b;\nend\n"
               "r = f(a=1, b=2);")
        with self.assertRaises(EvalError):
            run_source(src)

    def test_anonymous_positional_not_bound(self):
        with self.assertRaises(EvalError):
            run_source("f = @(a, b) a + b; r = f(a=1, b=2);")

    def test_positional_after_name_value_is_parse_error(self):
        with self.assertRaises(ParseError):
            run_source(VARARGIN_FN + "r = g(Name=1, 5);")

    def test_comma_pair_after_name_value_is_parse_error(self):
        with self.assertRaises(ParseError):
            run_source(VARARGIN_FN + "r = g(Name=1, 'Other', 2);")

    def test_indexing_is_not_name_value(self):
        with self.assertRaises((ParseError, EvalError)):
            run_source("A = [10 20; 30 40]; r = A(i=1);")

    def test_cell_contents_is_not_name_value(self):
        with self.assertRaises(ParseError):
            run_source("C = {1, 2}; r = C{i=1};")

    def test_invalid_names_are_parse_errors(self):
        for src in ("r = g(1=2);", "r = g('Name'=1);",
                    "r = g(end=1);"):
            with self.assertRaises(ParseError, msg=src):
                run_source(VARARGIN_FN + src)

    # ---- regressions: ==, assignment, indexing unchanged
    def test_equality_argument_unchanged(self):
        self.assertTrue(bool(env(
            "a = 1; f = @(x) x; r = f(a==1);")["r"].ravel()[0]))
        self.assertFalse(bool(env(
            "f = @(x) x; r = f(2==3);")["r"].ravel()[0]))

    def test_assignment_and_indexing_unchanged(self):
        e = env("A = [10 20; 30 40]; A(2, 1) = 99; x = A(2, 1); "
                "C = {1, 2}; y = C{2}; s = 0; "
                "for i = 1:3\n s = s + i;\nend")
        self.assertEqual(float(e["x"].ravel()[0]), 99)
        self.assertEqual(float(e["y"].ravel()[0]), 2)
        self.assertEqual(float(e["s"].ravel()[0]), 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
