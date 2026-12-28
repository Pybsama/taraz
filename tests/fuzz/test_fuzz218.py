#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 218 guard: string family.

Witness: fuzz_218.py, seeded differential fuzz against
the documented MathWorks contract -- 2,340 cases on each
of seeds 218218/2718/42, mismatches 1072/1081/1076
(3,229/7,020) before ext_fuzz218.py implemented the five
absent names (compose/strjust/matches/extract/
replaceBetween, 240/240 per seed), 832/841/836
(2,509/7,020) after.  The ordinary contract is exact
(contains family 0/720, replace, split scalar/whitespace,
strcmp/strncmp/strcat char/strlength, classic strfind/
strrep/strtok/strsplit/strjoin, lower/upper/strtrim/
deblank: 0 mismatches); every remaining mismatch is a
defect in mr.py or ext_phase367_extract.py that an ext
module cannot override (the loader raises on a name
collision), classified in ext_fuzz218.py.

TestStringGreen pins the correct behaviour, including
the five names implemented in ext_fuzz218.py.
TestCoreDefects218 encodes the correct MATLAB behaviour
per defect class (red until the coordinator patches
mr.py / ext_phase367_extract.py):
  1. Kind preservation erase/replace/strip/split/join.
  2. split orientation, dim, match output.
  3. join dimension, delimiter array, missing shape.
  4. count multi-pattern overlap.
  5. erase IgnoreCase.
  6. extract/insert positions, per-element patterns,
     Boundaries, missing.
  7. pad forms and missing.
  8. reverse missing.
  9. Error contract (IgnoreCase value, dim, strjoin).
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def data(v):
    return getattr(v, "data", v)


class TestStringGreen(unittest.TestCase):
    def test_contains_family(self):
        e = env('x=contains(["hello";missing],"ell");')
        self.assertEqual(e["x"].tolist(), [[True], [False]])
        e = env('x=startsWith("Hello",["he","lo"],'
                "'IgnoreCase',true);")
        self.assertTrue(e["x"][0, 0])
        e = env('x=endsWith("hello","");')
        self.assertTrue(e["x"][0, 0])
        e = env('x=count("aaaa","aa");')
        self.assertEqual(e["x"][0, 0], 2.0)
        e = env('x=count(missing,"a");')
        self.assertTrue(np.isnan(e["x"][0, 0]))

    def test_erase_replace_split_scalar(self):
        e = env('x=erase("hello","l");')
        self.assertEqual(data(e["x"]), [["heo"]])
        e = env('x=replace(["hello";missing],"l","L");')
        self.assertEqual(data(e["x"]), [["heLLo"], [None]])
        e = env('x=split("a,,b",",");')
        self.assertEqual(data(e["x"]), [["a"], [""], ["b"]])
        e = env('x=split("  a  b  ");')
        self.assertEqual(data(e["x"]), [["a"], ["b"]])
        e = env('x=join(["a","b"],"-");')
        self.assertEqual(data(e["x"]), [["a-b"]])

    def test_classic_and_case(self):
        e = env("x=strfind('aaaa','aa');")
        self.assertEqual(e["x"].tolist(), [[1.0, 2.0, 3.0]])
        e = env("[t,r]=strtok('  hi there');")
        self.assertEqual(e["t"], "hi")
        self.assertEqual(e["r"], " there")
        e = env("x=strsplit('a,,b',',','CollapseDelimiters',"
                "false);")
        self.assertEqual(data(e["x"]), [["a", "", "b"]])
        e = env("x=strjoin({'a','b'},'-');")
        self.assertEqual(e["x"], "a-b")
        e = env('x=lower(["AbC";missing]);')
        self.assertEqual(data(e["x"]), [["abc"], [None]])
        e = env('x=strlength(["hello";missing]);')
        self.assertEqual(e["x"][0, 0], 5.0)
        self.assertTrue(np.isnan(e["x"][1, 0]))

    def test_absent_names_implemented(self):
        e = env('x=compose("n=%d",[1;2]);')
        self.assertEqual(data(e["x"]), [["n=1"], ["n=2"]])
        e = env("x=compose('%d-%d',[1 2;3 4]);")
        self.assertEqual(data(e["x"]),
                         [["1-2"], ["3-4"]])
        e = env('x=compose("%s=%d",["a";"bb"],[1;2]);')
        self.assertEqual(data(e["x"]), [["a=1"], ["bb=2"]])
        e = env('x=strjust("hi  ");')
        self.assertEqual(data(e["x"]), [["  hi"]])
        e = env('x=strjust(" hi ","center");')
        self.assertEqual(data(e["x"]), [[" hi "]])
        e = env('x=matches("abc",["abc","z"]);')
        self.assertTrue(e["x"][0, 0])
        e = env('x=extract("a1b1","1");')
        self.assertEqual(data(e["x"]), [["1"], ["1"]])
        e = env('x=replaceBetween("aXbXc","a","c","Y");')
        self.assertEqual(data(e["x"]), [["aYc"]])
        e = env('x=replaceBetween("aXbXc","a","c","Y",'
                "'Boundaries','inclusive');")
        self.assertEqual(data(e["x"]), [["Y"]])


class TestCoreDefects218(unittest.TestCase):
    def test_1_kind_preservation(self):
        self.assertEqual(env("x=erase('hello','l');")["x"],
                         "heo")
        e = env("x=erase({'hello';'world'},'l');")
        self.assertIsInstance(e["x"], mr.CellArray)
        self.assertEqual(data(e["x"]), [["heo"], ["word"]])
        self.assertEqual(env("x=strip('  hi  ');")["x"], "hi")
        e = env("x=split('a,b',',');")
        self.assertIsInstance(e["x"], mr.CellArray)
        self.assertEqual(data(e["x"]), [["a"], ["b"]])
        e = env("x=join({'a','b'},'-');")
        self.assertIsInstance(e["x"], mr.CellArray)
        self.assertEqual(data(e["x"]), [["a-b"]])

    def test_2_split_orientation_dim_match(self):
        e = env('x=split(["a,b";"c,d"],",");')
        self.assertEqual(data(e["x"]),
                         [["a", "b"], ["c", "d"]])
        e = env('x=split(["a,b";"c,d"],",",1);')
        self.assertEqual(data(e["x"]),
                         [["a", "c"], ["b", "d"]])
        e = env('[x,m]=split("a,b,c",",");')
        self.assertEqual(data(e["x"]), [["a"], ["b"], ["c"]])
        self.assertEqual(data(e["m"]), [[","], [","]])
        with self.assertRaises(mr.EvalError):
            mr.run_source('x=split("a,b",",",0);')

    def test_3_join_dimension_delimiter_missing(self):
        e = env('x=join(["a","b";"c","d"],"-");')
        self.assertEqual(data(e["x"]), [["a-b"], ["c-d"]])
        e = env('x=join(["a","b";"c","d"],"-",1);')
        self.assertEqual(data(e["x"]), [["a-c", "b-d"]])
        e = env('x=join(["a";"b"],1);')
        self.assertEqual(data(e["x"]), [["a b"]])
        e = env('x=join(["a","b","c"],["-","_"]);')
        self.assertEqual(data(e["x"]), [["a-b_c"]])
        e = env('x=join(["a",missing;"c","d"],"-");')
        self.assertEqual(data(e["x"]), [[None], ["c-d"]])

    def test_4_count_multi_pattern(self):
        e = env('x=count("abab",["a","ab"]);')
        self.assertEqual(e["x"][0, 0], 2.0)
        e = env('x=count("hello",["lo","lo"]);')
        self.assertEqual(e["x"][0, 0], 1.0)

    def test_5_erase_ignore_case(self):
        e = env('x=erase("HELLO","l",'
                "'IgnoreCase',true);")
        self.assertEqual(data(e["x"]), [["HEO"]])

    def test_6_extract_insert_positions(self):
        e = env('x=extractBefore("hello",3);')
        self.assertEqual(data(e["x"]), [["he"]])
        e = env('x=extractAfter("hello",3);')
        self.assertEqual(data(e["x"]), [["lo"]])
        e = env('x=extractBetween("hello",2,4);')
        self.assertEqual(data(e["x"]), [["ell"]])
        e = env('x=extractBetween("aXbXc","a","c",'
                "'Boundaries','inclusive');")
        self.assertEqual(data(e["x"]), [["aXbXc"]])
        e = env('x=extractBefore(["hello";"world"],'
                '["l";"r"]);')
        self.assertEqual(data(e["x"]), [["he"], ["wo"]])
        e = env('x=extractBefore(["hello";missing],"l");')
        self.assertEqual(data(e["x"]), [["he"], [None]])
        e = env('x=insertBefore("hello",3,"Z");')
        self.assertEqual(data(e["x"]), [["heZllo"]])
        e = env('x=insertAfter("hello",3,"Z");')
        self.assertEqual(data(e["x"]), [["helZlo"]])

    def test_7_pad_forms(self):
        e = env('x=pad(["a";"bb"]);')
        self.assertEqual(data(e["x"]), [["a "], ["bb"]])
        e = env('x=pad(["a";"bb"],"left");')
        self.assertEqual(data(e["x"]), [[" a"], ["bb"]])
        e = env('x=pad("hi",6,"0");')
        self.assertEqual(data(e["x"]), [["hi0000"]])
        e = env('x=pad("hi",6,"left","0");')
        self.assertEqual(data(e["x"]), [["0000hi"]])
        e = env('x=pad(["a";missing],5);')
        self.assertEqual(data(e["x"]), [["a    "], [None]])

    def test_8_reverse_missing(self):
        e = env('x=reverse(["ab";missing]);')
        self.assertEqual(data(e["x"]), [["ba"], [None]])

    def test_9_error_contract(self):
        for src in ('x=contains("abc","a",'
                    "'IgnoreCase',\"yes\");",
                    'x=join(["a","b"],"-",0);',
                    'x=strjoin(["a";"b"],"-");'):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)


if __name__ == "__main__":
    unittest.main()
