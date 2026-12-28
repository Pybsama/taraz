#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 369 guard (Lane 1): string defects D1, D4, D5, D6 of
fuzz366-fa.md closed against the documented MathWorks
contract.  Before: num2str(x,3) errored, strsplit dropped
empty end pieces and had no matches output, str2num('[1 -2]')
returned [].  Witnesses are the documented examples:
num2str precision (maximum significant digits),
strsplit {' ','ain'} example with its exact matches cell,
and the empty last piece after a trailing delimiter.
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


class TestNum2strPrecision369(unittest.TestCase):
    def test_d1_precision(self):
        self.assertEqual(env("x=num2str(3.14159,3);")["x"], "3.14")
        self.assertEqual(env("x=num2str(pi,10);")["x"],
                         "3.141592654")
        self.assertEqual(env("x=num2str(eps,5);")["x"],
                         "2.2204e-16")
        self.assertEqual(
            env("x=num2str([1.5 -2.25;100 0.001],3);")["x"],
            "1.5 -2.25\n100 0.001")
        # formatSpec form unchanged
        self.assertEqual(env("x=num2str(3.14159,'%.2f');")["x"],
                         "3.14")

    def test_precision_invalid(self):
        for src in ("x=num2str(1,0);", "x=num2str(1,2.5);",
                    "x=num2str(1,[2 3]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestStrsplit369(unittest.TestCase):
    def test_d4_end_pieces_kept(self):
        self.assertEqual(env("x=strsplit(',a,',',');")["x"].data,
                         [["", "a", ""]])
        self.assertEqual(env("x=strsplit(' a  b ');")["x"].data,
                         [["", "a", "b", ""]])
        self.assertEqual(env("x=strsplit('a,,b,',',');")["x"].data,
                         [["a", "b", ""]])
        self.assertEqual(env("x=strsplit('');")["x"].data, [[""]])

    def test_d5_matches(self):
        e = env("[x,m]=strsplit('a,,b',',');")
        self.assertEqual(e["x"].data, [["a", "b"]])
        self.assertEqual(e["m"].data, [[",,"]])
        e = env("[x,m]=strsplit('abc',',');")
        self.assertEqual(e["x"].data, [["abc"]])
        self.assertEqual(e["m"].data, [[]])
        # documented multi-delimiter example, verbatim
        e = env("[x,m]=strsplit('The rain in Spain stays "
                "mainly in the plain.',{' ','ain'});")
        self.assertEqual(
            e["x"].data,
            [["The", "r", "in", "Sp", "stays", "m", "ly",
              "in", "the", "pl", "."]])
        self.assertEqual(
            e["m"].data,
            [[" ", "ain ", " ", "ain ", " ", "ain", " ",
              " ", " ", "ain"]])

    def test_no_collapse_and_regex(self):
        e = env("[x,m]=strsplit('a,,b,',',',"
                "'CollapseDelimiters',false);")
        self.assertEqual(e["x"].data, [["a", "", "b", ""]])
        self.assertEqual(e["m"].data, [[",", ",", ","]])
        e = env(r"[x,m]=strsplit('1.21m/s 1.985 m/s',"
                r"'\s*m/s\s*','DelimiterType',"
                r"'RegularExpression');")
        self.assertEqual(e["x"].data, [["1.21", "1.985", ""]])
        self.assertEqual(e["m"].data, [["m/s ", " m/s"]])

    def test_string_input(self):
        e = env('[x,m]=strsplit("a-b_c",{"-","_"});')
        self.assertIsInstance(e["x"], mr.StringArray)
        self.assertEqual(e["x"].data, [["a", "b", "c"]])
        self.assertEqual(e["m"].data, [["-", "_"]])


class TestStr2num369(unittest.TestCase):
    def test_d6_signed_entries(self):
        x = np.asarray(env("x=str2num('[1 -2]');")["x"],
                       dtype=float)
        self.assertEqual(x.tolist(), [[1.0, -2.0]])
        x = np.asarray(env("x=str2num('[1 -2; -3 4]');")["x"],
                       dtype=float)
        self.assertEqual(x.tolist(), [[1.0, -2.0], [-3.0, 4.0]])
        x = np.asarray(env("x=str2num('[-1.5e2 +3]');")["x"],
                       dtype=float)
        self.assertEqual(x.tolist(), [[-150.0, 3.0]])
        # failure still [] and variables still refused
        self.assertEqual(
            np.asarray(env("x=str2num('not a number');")["x"]).size,
            0)
        self.assertEqual(
            np.asarray(env("x=str2num('y + 1');")["x"]).size, 0)


if __name__ == "__main__":
    unittest.main()
