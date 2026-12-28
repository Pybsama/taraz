#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for compose / matches / extract / eraseBetween /
replaceBetween / isStringScalar / convertCharsToStrings /
convertStringsToChars / convertContainedStringsToChars
(Plan-2 step 217, Lane 1).

Reference values are the MathWorks documented examples /
semantics (pages read 2026-12-24):
- compose page: "%.8f" of pi -> "3.14159265"; pi/e with
  %.2e/%.5f sentence; "%d.^2 = %d" over X,Y column vectors
  -> 5x1; "The time is %d:%d" over a 2x4 array repeats the
  format as a second output column (2x2); fewer columns
  than operators leaves the extra operators unchanged;
  compose(txt) translates \\t escapes and leaves formatting
  operators (and \\\\) in place for a later call; a char
  formatSpec returns a cell array, a string formatSpec a
  string array; '%s' of pi overrides to %e
  (3.141593e+00) and of an integer code gives the
  character.
- matches page: ["Mercury","Venus","Earth","Mars"] against
  "Earth" -> [0 0 1 0]; a pat array matches if any element
  matches; 'IgnoreCase',true ignores case; the whole
  string must match, a substring does not.
- extract page semantics: all non-overlapping occurrences
  of the literal pattern(s), in text order, as a column
  for a scalar; extract(str,pos) is the character at the
  1-based position; an array input needs the same number
  of matches in every element (else an error, as with
  split/extractBetween) and yields one row per element,
  one column per match; char/cell input yields a cell
  array, string input a string array.
- eraseBetween page: text boundaries are kept by default
  and deleted with 'Boundaries','inclusive'; numeric
  positions are deleted including the boundary characters
  by default and kept with 'Boundaries','exclusive'
  (the "small|medium|large" 6,13 example).
- replaceBetween page: "The quick brown fox" between
  "quick " and " fox" -> "The quick red fox"; per-element
  start/end/newText arrays; "Edgar Allen Poe" positions
  7,11 -> "Edgar A. Poe"; 'Boundaries','exclusive' on
  positions 6,13 of "small|medium|large" -> 
  "small|regular|large"; 'Boundaries','inclusive' on
  'brown'/'jumps' replaces the boundaries too; char input
  stays char.
- isStringScalar: true only for a 1x1 string array
  (a missing string scalar counts).
- convertCharsToStrings page: char vector -> string
  scalar, cell array of character vectors -> string array
  of the same size, any other type unaltered, several
  arguments converted independently.
- convertStringsToChars page: string scalar -> character
  vector, other string array -> cell array of character
  vectors of the same size, empty/missing elements ->
  '', other types unaltered.
- convertContainedStringsToChars: string arrays at any
  level of a cell array or structure convert by the
  convertStringsToChars rules; everything else unaltered.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def grid(v):
    return [list(row) for row in v.data]


class TestCompose217(unittest.TestCase):
    def test_compose_documented_examples(self):
        e = env('a = compose("%.8f", pi);'
                'b = compose("The value of pi is %.2e; '
                'the value of e is %.5f.", [pi exp(1)]);'
                'X = [1 2 3 4 5]\'; Y = X.^2;'
                'c = compose("%d.^2 = %d", X, Y);')
        self.assertEqual(grid(e["a"]), [["3.14159265"]])
        self.assertEqual(
            grid(e["b"]),
            [["The value of pi is 3.14e+00; "
              "the value of e is 2.71828."]])
        self.assertEqual(grid(e["c"]),
                         [["1.^2 = 1"], ["2.^2 = 4"],
                          ["3.^2 = 9"], ["4.^2 = 16"],
                          ["5.^2 = 25"]])

    def test_compose_repeat_and_leftover_operators(self):
        e = env('a = compose("The time is %d:%d", '
                '[8 15 9 30; 10 20 11 50]);'
                'b = compose("Check-in time %d:%d; '
                'Check-out time %d:%d", [12 27; 11 16]);')
        self.assertEqual(grid(e["a"]),
                         [["The time is 8:15",
                           "The time is 9:30"],
                          ["The time is 10:20",
                           "The time is 11:50"]])
        self.assertEqual(
            grid(e["b"]),
            [["Check-in time 12:27; "
              "Check-out time %d:%d"],
             ["Check-in time 11:16; "
              "Check-out time %d:%d"]])

    def test_compose_char_spec_cell_and_escapes(self):
        e = env("a = compose('x%04d', 1:3);"
                'b = compose(["Name\\tLocation"; '
                '"Jones\\tUK"]);'
                "c = compose('line1\\n%s');"
                'd = compose("%d%%", 50);')
        self.assertEqual(type(e["a"]).__name__, "CellArray")
        self.assertEqual(grid(e["a"]),
                         [["x0001", "x0002", "x0003"]])
        self.assertEqual(grid(e["b"]),
                         [["Name\tLocation"],
                          ["Jones\tUK"]])
        self.assertEqual(grid(e["c"]), [["line1\n%s"]])
        self.assertEqual(grid(e["d"]), [["50%"]])

    def test_compose_text_and_numeric_conversions(self):
        e = env('a = compose("%s", pi);'
                'b = compose("%s", 65);'
                'c = compose("%s-%d", "n", 7);'
                'd = compose("%5.1f|%-5d|%+d|%05d", '
                '[3.14 7 7 7]);'
                'f = compose("%x %o %e", [255 8 12345]);')
        self.assertEqual(grid(e["a"]), [["3.141593e+00"]])
        self.assertEqual(grid(e["b"]), [["A"]])
        self.assertEqual(grid(e["c"]), [["n-7"]])
        self.assertEqual(grid(e["d"]),
                         [["  3.1|7    |+7|00007"]])
        self.assertEqual(grid(e["f"]),
                         [["ff 10 1.234500e+04"]])

    def test_compose_rejects(self):
        for src in ('a = compose("no operators", 1);',
                    'a = compose("%*d", 5, 3);',
                    'a = compose("%q", 1);',
                    'a = compose(42, 1);'):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestMatchesExtract217(unittest.TestCase):
    def test_matches_documented(self):
        e = env('str = ["Mercury","Venus","Earth","Mars"];'
                'a = matches(str, "Earth");'
                'b = matches(str, ["Venus","Mars"]);'
                'c = matches("Earth", "earth", '
                "'IgnoreCase', true);"
                'd = matches("Earth", "art");'
                "f = matches('cat', 'cat');")
        self.assertEqual(np.asarray(e["a"]).tolist(),
                         [[False, False, True, False]])
        self.assertEqual(np.asarray(e["b"]).tolist(),
                         [[False, True, False, True]])
        self.assertEqual(np.asarray(e["c"]).tolist(),
                         [[True]])
        self.assertEqual(np.asarray(e["d"]).tolist(),
                         [[False]])
        self.assertEqual(np.asarray(e["f"]).tolist(),
                         [[True]])

    def test_extract_literal_occurrences(self):
        e = env('a = extract("The quick brown fox", '
                '["quick","fox"]);'
                'b = extract("banana", "a");'
                'c = extract("banana", "z");'
                "d = extract('hello world', 'o');")
        self.assertEqual(grid(e["a"]), [["quick"], ["fox"]])
        self.assertEqual(grid(e["b"]),
                         [["a"], ["a"], ["a"]])
        self.assertEqual(e["c"].shape, (0, 0))
        self.assertEqual(type(e["d"]).__name__, "CellArray")
        self.assertEqual(grid(e["d"]), [["o"], ["o"]])

    def test_extract_position_and_array(self):
        e = env('a = extract("hello", 2);'
                'b = extract(["cat";"dog"], 1);'
                'c = extract(["aXbXc";"dXeXf"], "X");')
        self.assertEqual(grid(e["a"]), [["e"]])
        self.assertEqual(grid(e["b"]), [["c"], ["d"]])
        self.assertEqual(grid(e["c"]),
                         [["X", "X"], ["X", "X"]])

    def test_extract_unequal_matches_rejected(self):
        with self.assertRaises(EvalError):
            env('a = extract(["banana";"cat"], "a");')
        with self.assertRaises(EvalError):
            env('a = extract("hi", 5);')
        with self.assertRaises(EvalError):
            env('a = extract("hi", "");')


class TestBetween217(unittest.TestCase):
    def test_replace_between_documented(self):
        e = env('a = replaceBetween("The quick brown '
                'fox", "quick ", " fox", "red");'
                'str = ["The quick brown fox jumps";'
                '"over the lazy dog"];'
                'b = replaceBetween(str, ["quick ";"the "], '
                '[" fox";" dog"], ["red";"sleeping"]);'
                'c = replaceBetween("Edgar Allen Poe", '
                "7, 11, 'A.');"
                'd = replaceBetween("small|medium|large", '
                '6, 13, "regular", '
                "'Boundaries', 'exclusive');"
                'f = replaceBetween("The quick brown fox '
                'jumps over the lazy dog", '
                "'brown', 'jumps', \"red bird flies\", "
                "'Boundaries', 'inclusive');")
        self.assertEqual(grid(e["a"]),
                         [["The quick red fox"]])
        self.assertEqual(
            grid(e["b"]),
            [["The quick red fox jumps"],
             ["over the sleeping dog"]])
        self.assertEqual(grid(e["c"]),
                         [["Edgar A. Poe"]])
        self.assertEqual(grid(e["d"]),
                         [["small|regular|large"]])
        self.assertEqual(
            grid(e["f"]),
            [["The quick red bird flies over "
              "the lazy dog"]])

    def test_replace_between_char_and_all_pairs(self):
        e = env("chr = 'mushrooms, peppers, and onions';"
                "a = replaceBetween(chr, 12, 18, "
                "'pineapple');"
                'b = replaceBetween("a[b]c[d]e", "[", "]", '
                '"X");'
                'c = replaceBetween("no marks", "[", "]", '
                '"X");')
        self.assertEqual(e["a"],
                         "mushrooms, pineapple, and onions")
        self.assertEqual(grid(e["b"]), [["a[X]c[X]e"]])
        self.assertEqual(grid(e["c"]), [["no marks"]])

    def test_erase_between_boundaries(self):
        e = env('a = eraseBetween("Hello, world!", '
                '"Hello", "world");'
                'b = eraseBetween("Hello, world!", '
                '"Hello", "world", '
                "'Boundaries', 'inclusive');"
                'c = eraseBetween("Hello, world!", 6, 12);'
                'd = eraseBetween("small|medium|large", '
                "6, 13, 'Boundaries', 'exclusive');")
        self.assertEqual(grid(e["a"]), [["Helloworld!"]])
        self.assertEqual(grid(e["b"]), [["!"]])
        self.assertEqual(grid(e["c"]), [["Hello!"]])
        self.assertEqual(grid(e["d"]), [["small||large"]])

    def test_between_rejects(self):
        for src in ('a = replaceBetween("abc", "a", 2, '
                    '"X");',
                    'a = eraseBetween("abc", 3, 2);',
                    'a = eraseBetween("abc", 1, 9);',
                    'a = eraseBetween("abc", "a", "c", '
                    "'Boundaries', 'middle');"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestConvert217(unittest.TestCase):
    def test_is_string_scalar(self):
        e = env('a = isStringScalar("x");'
                'b = isStringScalar(["x","y"]);'
                "c = isStringScalar('x');"
                'd = isStringScalar(string(missing));'
                'f = isStringScalar(42);')
        got = [bool(np.asarray(e[k]).ravel()[0])
               for k in "abcdf"]
        self.assertEqual(got,
                         [True, False, False, True, False])

    def test_convert_chars_to_strings(self):
        e = env("a = convertCharsToStrings('hello');"
                "b = convertCharsToStrings({'a','bb';"
                "'ccc','d'});"
                '[c, d, f] = convertCharsToStrings('
                "'x', 42, \"y\");")
        self.assertEqual(type(e["a"]).__name__,
                         "StringArray")
        self.assertEqual(grid(e["a"]), [["hello"]])
        self.assertEqual(grid(e["b"]),
                         [["a", "bb"], ["ccc", "d"]])
        self.assertEqual(grid(e["c"]), [["x"]])
        self.assertEqual(np.asarray(e["d"]).tolist(),
                         [[42.0]])
        self.assertEqual(grid(e["f"]), [["y"]])

    def test_convert_strings_to_chars(self):
        e = env('a = convertStringsToChars("hello");'
                'b = convertStringsToChars(["a","bb";'
                '"ccc","d"]);'
                '[c, d] = convertStringsToChars('
                '["x", string(missing)], [1 2]);')
        self.assertEqual(e["a"], "hello")
        self.assertEqual(type(e["b"]).__name__, "CellArray")
        self.assertEqual(grid(e["b"]),
                         [["a", "bb"], ["ccc", "d"]])
        self.assertEqual(grid(e["c"]), [["x", ""]])
        self.assertEqual(np.asarray(e["d"]).tolist(),
                         [[1.0, 2.0]])

    def test_convert_contained(self):
        e = env('C = {"keep", "text"; 4, ["little", '
                '"matron"]};'
                'a = convertContainedStringsToChars(C);'
                "S = struct('title', \"Report\", 'n', 3, "
                "'tags', [\"x\",\"y\"]);"
                'b = convertContainedStringsToChars(S);'
                'c = convertContainedStringsToChars('
                '"top");')
        self.assertEqual(e["a"].data[0][0], "keep")
        self.assertEqual(e["a"].data[0][1], "text")
        self.assertEqual(
            np.asarray(e["a"].data[1][0]).tolist(), [[4.0]])
        inner = e["a"].data[1][1]
        self.assertEqual(type(inner).__name__, "CellArray")
        self.assertEqual(grid(inner), [["little", "matron"]])
        fields = e["b"].data[0][0]
        self.assertEqual(fields["title"], "Report")
        self.assertEqual(np.asarray(fields["n"]).tolist(),
                         [[3.0]])
        self.assertEqual(grid(fields["tags"]), [["x", "y"]])
        self.assertEqual(e["c"], "top")


if __name__ == "__main__":
    unittest.main()
