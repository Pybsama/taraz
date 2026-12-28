#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 373 guard (Lane 1): fuzz366 catalogue D2, D3, D7
closed against the documented MathWorks contract.

- D2 num2str default digits depend on magnitude:
  num2str(pi) '3.1416', num2str(eps) '2.2204e-16' (documented
  examples), num2str([pi 100]) '3.141593 100'.
- D3 sprintf documented conversions: '%d' of 'a' is '97',
  '%s' of 65 is 'A' and of [65 66 67] 'ABC', '%s' of pi is
  overridden to '3.141593e+00', '%u'/'%x' of -1 wrap to
  '4294967295'/'ffffffff', and the n$ identifier reorders
  inputs ('%3$s %2$s %1$s %2$s' of A,B,C is 'C B A B').
  The escape sub-claim needed no change: a single backslash
  in the format already gave a newline, and a doubled
  backslash is the documented literal backslash.
- D7 empty shapes: strfind no hit is [] (0x0), regexp 'match'
  no match is a 1x0 cell, isletter/isspace/isstrprop of ''
  are 0x0 logical.

D8 (strvcat) and the fuzz370 repmat-char residue stay open:
both need a multi-row char matrix type the core does not
model (char is a row string); the fuzz canon cannot even
represent the expected charmatrix token yet.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def size(src):
    return np.asarray(env(src)["x"], dtype=float).ravel().tolist()


class TestNum2strDefault373(unittest.TestCase):
    def test_d2_documented_examples(self):
        self.assertEqual(env("x=num2str(pi);")["x"], "3.1416")
        self.assertEqual(env("x=num2str(eps);")["x"],
                         "2.2204e-16")
        self.assertEqual(env("x=num2str(100);")["x"], "100")
        self.assertEqual(env("x=num2str(-2.5);")["x"], "-2.5")
        self.assertEqual(env("x=num2str(0);")["x"], "0")

    def test_d2_magnitude_digits(self):
        self.assertEqual(env("x=num2str([pi 1]);")["x"],
                         "3.1416 1")
        self.assertEqual(env("x=num2str([pi 100]);")["x"],
                         "3.141593 100")
        self.assertEqual(env("x=num2str([pi 15000]);")["x"],
                         "3.14159265 15000")
        self.assertEqual(env("x=num2str(1234567);")["x"],
                         "1234567")

    def test_d2_special_and_complex(self):
        self.assertEqual(env("x=num2str(inf);")["x"], "Inf")
        self.assertEqual(env("x=num2str(-inf);")["x"], "-Inf")
        self.assertEqual(env("x=num2str(nan);")["x"], "NaN")
        self.assertEqual(env("x=num2str(1+2i);")["x"], "1+2i")
        self.assertEqual(env("x=num2str(pi+pi*1i);")["x"],
                         "3.1416+3.1416i")
        self.assertEqual(env("x=num2str([]);")["x"], "")


class TestSprintfConversions373(unittest.TestCase):
    def test_d3_char_and_text(self):
        self.assertEqual(env("x=sprintf('%d','a');")["x"], "97")
        self.assertEqual(env("x=sprintf('%f','a');")["x"],
                         "97.000000")
        self.assertEqual(env("x=sprintf('%s',65);")["x"], "A")
        self.assertEqual(
            env("x=sprintf('%s',[65 66 67]);")["x"], "ABC")
        self.assertEqual(env("x=sprintf('%s',pi);")["x"],
                         "3.141593e+00")

    def test_d3_unsigned_wrap(self):
        self.assertEqual(env("x=sprintf('%u',-1);")["x"],
                         "4294967295")
        self.assertEqual(env("x=sprintf('%x',-1);")["x"],
                         "ffffffff")
        self.assertEqual(env("x=sprintf('%X',-1);")["x"],
                         "FFFFFFFF")
        self.assertEqual(env("x=sprintf('%u',5);")["x"], "5")
        self.assertEqual(env("x=sprintf('%#o',8);")["x"], "010")
        self.assertEqual(env("x=sprintf('%#x',255);")["x"],
                         "0xff")

    def test_d3_positional(self):
        self.assertEqual(
            env("x=sprintf('%2$s %1$s','a','b');")["x"], "b a")
        self.assertEqual(
            env("x=sprintf('%3$s %2$s %1$s %2$s',"
                "'A','B','C');")["x"], "C B A B")
        with self.assertRaises(mr.EvalError):
            env("x=sprintf('%3$s','a','b');")

    def test_d3_escapes_already_documented(self):
        self.assertEqual(env(r"x=sprintf('a\nb');")["x"],
                         "a\nb")
        self.assertEqual(env(r"x=sprintf('a\\nb');")["x"],
                         r"a\nb")


class TestEmptyShapes373(unittest.TestCase):
    def test_d7_strfind(self):
        self.assertEqual(size("x=size(strfind('bb','a'));"),
                         [0, 0])
        self.assertEqual(
            size("y=strfind({'b','a'},'a'); x=size(y{1});"),
            [0, 0])
        self.assertEqual(
            np.asarray(env("x=strfind('aaaa','aa');")["x"])
            .ravel().tolist(), [1, 2, 3])

    def test_d7_regexp(self):
        self.assertEqual(
            size("x=size(regexp('cd','a','match'));"), [1, 0])
        self.assertEqual(
            size("x=size(regexp('cd','(a)','tokens'));"),
            [1, 0])
        self.assertEqual(
            env("x=regexp('a1 b22','\\d+','match');")["x"].data,
            [["1", "22"]])

    def test_d7_predicates(self):
        self.assertEqual(size("x=size(isletter(''));"), [0, 0])
        self.assertEqual(size("x=size(isspace(''));"), [0, 0])
        self.assertEqual(
            size("x=size(isstrprop('','cntrl'));"), [0, 0])
        self.assertEqual(
            size("y=isstrprop('','alpha',"
                 "'ForceCellOutput',true); x=size(y{1});"),
            [0, 0])
        self.assertEqual(
            np.asarray(env("x=isletter('A1');")["x"])
            .ravel().tolist(), [True, False])


if __name__ == "__main__":
    unittest.main()
