#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for isletter / isspace / isstrprop
(Plan-2 step 225, Lane 1).

All three were undefined in Taraz (probed 2026-12-24:
run_source("a=isletter('abc123');") and the isspace /
isstrprop equivalents raised EvalError, undefined
function).

Reference values are the MathWorks documented examples /
semantics (pages read 2026-12-24):
- isstrprop page: isstrprop('ABC123','alpha') ->
  [1 1 1 0 0 0]; chr='123 Maple Street',
  isstrprop(chr,'alpha') -> 1x16
  [0 0 0 0 1 1 1 1 1 0 1 1 1 1 1 1] and find -> indices
  5..9,11..16; string scalar "123 Maple Street" with
  'digit' -> [1 1 1 0 ...]; nonscalar string array
  ["123 Maple St.";"456 Oak St."] with 'wspace' -> 2x1
  cell {[0 0 0 1 0 0 0 0 0 1 0 0 0]};
  {[0 0 0 1 0 0 0 1 0 0 0]}, and a cell array of the
  same character vectors gives the same cell result;
  'A horse! A horse! My kingdom for a horse!' with
  'punct','ForceCellOutput',true -> 1x1 cell whose
  find is [8 17 41]; numeric X=[77 65 84 76 65 66] with
  'alpha' -> all 1 (numbers are Unicode character
  codes, floating values rounded to nearest integer).
  Categories: alpha, alphanum, cntrl, digit, graphic,
  lower, print, punct, wspace, upper, xdigit, classified
  by the Unicode standard; graphic excludes unassigned,
  whitespace, line/paragraph separators, control,
  private-use and surrogate characters; print is graphic
  plus char(32); wspace includes the ANSI C whitespace
  {' ','\\t','\\n','\\r','\\v','\\f'} plus other Unicode
  whitespace; cntrl covers e.g. char(0:20).
- isspace page: chr='123 Main St.', isspace(chr) ->
  1x12 [0 0 0 1 0 0 0 0 1 0 0 0]; all Unicode
  whitespace is recognised; if the input is not a
  character array or string scalar the result is
  logical 0 (false); a nonscalar string array throws
  an error (use isstrprop for those).
- isletter: same input contract as isspace; documented
  example s='A1,B2,C3', isletter(s) -> [1 0 0 1 0 0 1 0].
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def tf(v):
    a = np.asarray(v)
    assert a.dtype == bool, f"not logical: {v!r}"
    return a.tolist()


def cell_tf(v):
    return [[tf(c) for c in row] for row in v.data]


class TestIsletterIsspace225(unittest.TestCase):
    def test_isletter_documented(self):
        e = env("a = isletter('A1,B2,C3');"
                'b = isletter("A1,B2,C3");'
                "c = isletter('');"
                "d = isletter(65);"
                "e = isletter({'abc'});"
                "f = isletter(true);")
        self.assertEqual(tf(e["a"]),
                         [[True, False, False, True,
                           False, False, True, False]])
        self.assertEqual(tf(e["b"]), tf(e["a"]))
        # step 373: '' is 0x0 char, so the result is 0x0
        self.assertEqual(np.asarray(e["c"]).shape, (0, 0))
        # not char / string scalar -> logical 0
        self.assertEqual([tf(e[k]) for k in "def"],
                         [[[False]]] * 3)

    def test_isspace_documented(self):
        e = env("a = isspace('123 Main St.');"
                "b = isspace(char([97 9 10 13 11 12 32 98]));"
                "c = isspace(32);"
                "d = isspace(char(160));")
        self.assertEqual(
            tf(e["a"]),
            [[False, False, False, True, False, False,
              False, False, True, False, False, False]])
        self.assertEqual(
            tf(e["b"]),
            [[False, True, True, True, True, True,
              True, False]])
        self.assertEqual(tf(e["c"]), [[False]])
        self.assertEqual(tf(e["d"]), [[True]])  # NBSP

    def test_isletter_isspace_nonscalar_string_errors(self):
        for src in ('a = isletter(["ab";"cd"]);',
                    'a = isspace(["a b";"c d"]);',
                    "a = isletter('a','b');",
                    "a = isspace;"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestIsstrprop225(unittest.TestCase):
    def test_alpha_digit_documented(self):
        e = env("a = isstrprop('ABC123','alpha');"
                "chr = '123 Maple Street';"
                "b = isstrprop(chr,'alpha');"
                "idx = find(b);"
                'c = isstrprop("123 Maple Street",'
                "              'digit');")
        self.assertEqual(tf(e["a"]),
                         [[True, True, True,
                           False, False, False]])
        self.assertEqual(
            tf(e["b"]),
            [[False, False, False, False, True, True,
              True, True, True, False, True, True, True,
              True, True, True]])
        self.assertEqual(
            np.asarray(e["idx"], dtype=float).tolist(),
            [[5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16]])
        self.assertEqual(
            tf(e["c"]),
            [[True, True, True] + [False] * 13])

    def test_all_eleven_categories(self):
        cats = ["alpha", "alphanum", "cntrl", "digit",
                "graphic", "lower", "print", "punct",
                "wspace", "upper", "xdigit"]
        src = "".join(
            f"{c} = isstrprop('Aa1 !','{c}');"
            for c in cats)
        e = env(src)
        want = {
            "alpha":    [1, 1, 0, 0, 0],
            "alphanum": [1, 1, 1, 0, 0],
            "cntrl":    [0, 0, 0, 0, 0],
            "digit":    [0, 0, 1, 0, 0],
            "graphic":  [1, 1, 1, 0, 1],
            "lower":    [0, 1, 0, 0, 0],
            "print":    [1, 1, 1, 1, 1],
            "punct":    [0, 0, 0, 0, 1],
            "wspace":   [0, 0, 0, 1, 0],
            "upper":    [1, 0, 0, 0, 0],
            "xdigit":   [1, 1, 1, 0, 0],
        }
        for c in cats:
            self.assertEqual(
                tf(e[c]),
                [[bool(x) for x in want[c]]], c)

    def test_cntrl_graphic_print_edges(self):
        e = env("s = char([0 20 31 127 9 32 160 65]);"
                "a = isstrprop(s,'cntrl');"
                "b = isstrprop(s,'graphic');"
                "c = isstrprop(s,'print');"
                "d = isstrprop(s,'wspace');")
        self.assertEqual(
            tf(e["a"]),
            [[True, True, True, True,
              True, False, False, False]])
        # only 'A' is graphic; NBSP and space are not
        self.assertEqual(tf(e["b"]),
                         [[False] * 7 + [True]])
        # print = graphic + char(32) only (not NBSP)
        self.assertEqual(
            tf(e["c"]),
            [[False, False, False, False,
              False, True, False, True]])
        self.assertEqual(
            tf(e["d"]),
            [[False, False, False, False,
              True, True, True, False]])

    def test_numeric_codes_documented(self):
        e = env("X = [77 65 84 76 65 66];"
                "a = isstrprop(X,'alpha');"
                "b = isstrprop([65 32; 49 33],'alpha');"
                "c = isstrprop([65.4 32.6],'punct');"
                "d = isstrprop(uint8([65 32]),'alpha');")
        self.assertEqual(tf(e["a"]), [[True] * 6])
        self.assertEqual(tf(e["b"]),
                         [[True, False], [False, False]])
        # rounded to nearest code: 65='A', 33='!'
        self.assertEqual(tf(e["c"]), [[False, True]])
        self.assertEqual(tf(e["d"]), [[True, False]])

    def test_string_and_cell_arrays_documented(self):
        e = env('str = ["123 Maple St.";"456 Oak St."];'
                "a = isstrprop(str,'wspace');"
                "C = {'123 Maple St.';'456 Oak St.'};"
                "b = isstrprop(C,'wspace');"
                "c = isstrprop({'ab1','c d'},'digit');")
        want = [[[[False, False, False, True, False,
                   False, False, False, False, True,
                   False, False, False]]],
                [[[False, False, False, True, False,
                   False, False, True, False, False,
                   False]]]]
        self.assertEqual(cell_tf(e["a"]), want)
        self.assertEqual(cell_tf(e["b"]), want)
        self.assertEqual(
            cell_tf(e["c"]),
            [[[[False, False, True]],
              [[False, False, False]]]])

    def test_force_cell_output_documented(self):
        e = env("chr = 'A horse! A horse! "
                "My kingdom for a horse!';"
                "a = isstrprop(chr,'punct',"
                "              'ForceCellOutput',true);"
                "idx = find(a{1});"
                "b = isstrprop('ab1','alpha',"
                "              'ForceCellOutput',false);"
                'c = isstrprop("ab1","alpha");')
        self.assertEqual(
            np.asarray(e["idx"], dtype=float).tolist(),
            [[8, 17, 41]])
        self.assertEqual(tf(e["b"]),
                         [[True, True, False]])
        self.assertEqual(tf(e["c"]),
                         [[True, True, False]])

    def test_unicode_letters_and_digits(self):
        e = env("a = isletter(char([233 223 1575 1576]));"
                "b = isstrprop(char(1635),'digit');"
                "c = isstrprop('gG','xdigit');")
        # e-acute, sharp-s, Arabic letters are letters
        self.assertEqual(tf(e["a"]), [[True] * 4])
        # Arabic-Indic digit three is a numeric digit
        self.assertEqual(tf(e["b"]), [[True]])
        self.assertEqual(tf(e["c"]), [[False, False]])

    def test_errors(self):
        for src in ("a = isstrprop('abc','bogus');",
                    "a = isstrprop('abc','alnum');",
                    "a = isstrprop('abc');",
                    "a = isstrprop('abc','alpha',"
                    "              'ForceCellOutput',2);",
                    "a = isstrprop('abc','alpha',"
                    "              'Bogus',true);",
                    "a = isstrprop({'ab',5},'alpha');",
                    "a = isstrprop(true,'alpha');",
                    "a = isstrprop([65 1i],'alpha');"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
