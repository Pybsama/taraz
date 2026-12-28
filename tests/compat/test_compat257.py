#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the validation family (Plan-2 step 257, Lane 1).

mustBeUnderlyingType, mustBeNonzeroLengthText, mustBeFile,
mustBeFolder and validatestring were entirely undefined in
Taraz (coordinator verified missing from mr.BUILTINS at 2767
builtins; re-verified before this step), although the rest of
the mustBe* family exists as standalone builtins
(ext_phase616_arguments2).  The MathWorks reference pages
(R2026b) are the contract:

- validatestring(str, validStrings[, argIdx | funcName[,
  varName[, argIdx]]]): unambiguous case-insensitive partial
  (leading-character) matching; returns the full matched
  text, as a string scalar if validStrings is a string array
  and as a character vector if it is a cellstr.  Documented
  examples: ["wind","wonder","when"] with "wind" -> "wind"
  and "WON" -> "wonder"; ["showcase","show up","showtimes"]
  with "show" errors (multiple partial matches, none a
  substring of another); ["righteously","right","righteous"]
  with "rig" -> "right" (shortest match when each match is
  a substring of another); the ball/barn/bell table (exact,
  partial, shortest, ambiguous, no match); findArea's
  validatestring(shape, expectedShapes, 1) with 'Rect' ->
  'rectangle' and 'octagon' an error, and the
  (units, expectedUnits, mfilename, 'units', 4) form.
- mustBeUnderlyingType(value, typenames): typenames is a
  character vector, string scalar, string array or cellstr
  (multiple since R2024a); throws unless the underlying type
  (underlyingType) is one of them; returns nothing.
  Documented examples: a distributed single array against
  "double" throws, against ["double","single"] passes for
  both single and double data; a cell array {1,2,3} against
  "double" throws (containers are identified by container
  class) and against "cell" passes; magic(4) is double.
  Taraz has no distributed arrays, so gpuArray (the other
  documented underlying-type container) carries that
  example.  Classification mirrors mr.py's _class_name (the
  arguments-block mustBeA classification, dtype-aware:
  single/int32/uint8 name themselves), not the dtype-blind
  kind_of of the standalone phase-616 validators.
- mustBeNonzeroLengthText(value): throws if value is not
  text (string array, character array or cellstr) or any
  element has zero length; returns nothing.  Documented:
  txt = "" throws; 'foo' passes.
- mustBeFile(path): path is a string scalar or character
  vector; throws unless it refers to an existing file
  (isfile); returns nothing.  Documented: a folder path
  throws.
- mustBeFolder(path): path is a string scalar, character
  vector, string array or cellstr; throws unless every
  element refers to an existing folder (isfolder); returns
  nothing.  Documented: a file path ('myFunct.m') throws.

Catalogued rejected, never approximated:
- arguments-block use ({mustBeFile} etc.): mr.py's
  _run_validator is a hardcoded list and rejects unknown
  mustBe* validators there; the mechanism is not generic,
  so these five work as standalone functions only until an
  mr.py lane admits them.  The guard pins that rejection.
- validatestring with empty str: undocumented; rejected
  with an error instead of guessing a shortest match.
- mustBeFile with a string array / cellstr of several
  paths: the page documents a single path (unlike
  mustBeFolder, which documents several), so arrays are
  rejected by name.
"""
import os
import unittest

from mr import EvalError, run_source

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MR_PY = os.path.join(HERE, "mr.py")


def env(src):
    return run_source(src).env


def q(path):
    return "'" + path.replace("'", "''") + "'"


class TestExist257(unittest.TestCase):
    def test_all_five_exist(self):
        e = env("a=exist('mustBeUnderlyingType');"
                "b=exist('mustBeNonzeroLengthText');"
                "c=exist('mustBeFile'); d=exist('mustBeFolder');"
                "f=exist('validatestring');")
        for k in "abcdf":
            self.assertEqual(e[k].tolist(), [[5]], k)


class TestValidatestring257(unittest.TestCase):
    def test_documented_wind_wonder_when(self):
        e = env('vs=["wind","wonder","when"];'
                'a=validatestring("wind",vs);'
                'b=validatestring("WON",vs);'
                'c=class(a);')
        self.assertEqual(e["a"].data, [["wind"]])
        self.assertEqual(e["b"].data, [["wonder"]])
        self.assertEqual(e["c"], "string")

    def test_documented_ambiguous_show(self):
        with self.assertRaises(EvalError):
            run_source('vs=["showcase","show up","showtimes"];'
                       'x=validatestring("show",vs);')

    def test_documented_shortest_match_right(self):
        e = env('vs=["righteously","right","righteous"];'
                'x=validatestring("rig",vs);')
        self.assertEqual(e["x"].data, [["right"]])

    def test_documented_ball_table(self):
        # exact / partial / shortest, from the page's table;
        # cellstr validStrings returns a character vector
        e = env("a=validatestring('ball',{'ball','barn','bell'});"
                "b=validatestring('ball',{'balloon','barn'});"
                "c=validatestring('ball',"
                "{'ballo','balloo','balloon'});"
                "k=class(a);")
        self.assertEqual(e["a"], "ball")
        self.assertEqual(e["b"], "balloon")
        self.assertEqual(e["c"], "ballo")
        self.assertEqual(e["k"], "char")
        for src in ("x=validatestring('ball',"
                    "{'balloon','ballet'});",   # ambiguous
                    "x=validatestring('ball',{'barn','bell'});"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_documented_findarea_forms(self):
        e = env("es={'square','rectangle','triangle'};"
                "a=validatestring('Rect',es,1);"
                "eu={'cm','m','in','ft','yds'};"
                "b=validatestring('TRI',es,'findArea','shape',1);"
                "c=validatestring('c',eu,'findArea','units',4);"
                "d=validatestring('cm',eu,'findArea');")
        self.assertEqual(e["a"], "rectangle")
        self.assertEqual(e["b"], "triangle")
        # 'c' is an unambiguous partial match to 'cm' only
        self.assertEqual(e["c"], "cm")
        self.assertEqual(e["d"], "cm")
        for src in (
                "x=validatestring('octagon',"
                "{'square','rectangle','triangle'},1);",
                "x=validatestring('mi',{'cm','m','in','ft','yds'},"
                "'findArea','units',4);"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_exact_wins_and_case_insensitive(self):
        e = env("a=validatestring('circle',"
                "{'circle','circumference'});"
                "b=validatestring('CIRCUM',"
                "{'circle','circumference'});"
                "c=validatestring('CIRCLE',"
                "{'circle','circumference'});")
        self.assertEqual(e["a"], "circle")
        self.assertEqual(e["b"], "circumference")
        self.assertEqual(e["c"], "circle")
        # 'circ' prefixes both and neither contains the other
        with self.assertRaises(EvalError):
            run_source("x=validatestring('circ',"
                       "{'circle','circumference'});")

    def test_validatestring_rejections(self):
        for src in ("x=validatestring('',{'a','b'});",
                    "x=validatestring(3,{'a'});",
                    "x=validatestring('a',3);",
                    "x=validatestring('a',{'a'},0);",
                    "x=validatestring('a',{'a'},1.5);",
                    "x=validatestring('a');",
                    "x=validatestring('a',{'a'},'f','v',1,2);",
                    "x=validatestring('a',{'a',3});",
                    "x=validatestring('zzz',{'a','b'});"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


class TestMustBeUnderlyingType257(unittest.TestCase):
    def test_documented_container_examples(self):
        # distributed(single) vs "double" throws, vs
        # ["double","single"] passes; gpuArray is Taraz's
        # underlying-type container
        env('x=gpuArray(single(1:10));'
            'mustBeUnderlyingType(x,["double","single"]);'
            'y=gpuArray(double(1:10));'
            'mustBeUnderlyingType(y,["double","single"]);'
            'mustBeUnderlyingType(y,"double");'
            'mustBeUnderlyingType(x,"single");')
        with self.assertRaises(EvalError):
            run_source('x=gpuArray(single(1:10));'
                       'mustBeUnderlyingType(x,"double");')

    def test_documented_cell_container(self):
        env("x={1,2,3}; mustBeUnderlyingType(x,\"cell\");")
        with self.assertRaises(EvalError):
            run_source("x={1,2,3};"
                       "mustBeUnderlyingType(x,\"double\");")

    def test_numeric_and_text_classes(self):
        env("mustBeUnderlyingType(magic(4),'double');"
            "mustBeUnderlyingType(single(3),'single');"
            "mustBeUnderlyingType(int32(3),'int32');"
            "mustBeUnderlyingType(uint8(3),{'uint8','int8'});"
            "mustBeUnderlyingType(true,'logical');"
            "mustBeUnderlyingType('ab','char');"
            'mustBeUnderlyingType("ab","string");'
            "mustBeUnderlyingType(struct('a',1),'struct');"
            "mustBeUnderlyingType(table([1]),'table');"
            "mustBeUnderlyingType(datetime(2020,1,1),'datetime');"
            "mustBeUnderlyingType(hours(2),'duration');"
            "mustBeUnderlyingType(categorical({'a'}),"
            "'categorical');"
            "mustBeUnderlyingType(sparse([1]),'double');"
            "mustBeUnderlyingType(sparse(true),'logical');")
        for src in ("mustBeUnderlyingType(magic(4),'single');",
                    "mustBeUnderlyingType(single(3),'double');",
                    "mustBeUnderlyingType(3,'numeric');",
                    "mustBeUnderlyingType(3,3);",
                    "mustBeUnderlyingType(3);",
                    "mustBeUnderlyingType(3,{'double',3});"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_returns_nothing(self):
        e = env("r=mustBeUnderlyingType(3,'double'); n=numel(r);")
        self.assertEqual(e["n"].tolist(), [[0]])


class TestMustBeNonzeroLengthText257(unittest.TestCase):
    def test_documented_examples(self):
        env("mustBeNonzeroLengthText('foo');"
            'mustBeNonzeroLengthText("foo");'
            'mustBeNonzeroLengthText(["a","b"]);'
            "mustBeNonzeroLengthText({'a','b'});")
        for src in ('txt=""; mustBeNonzeroLengthText(txt);',
                    "mustBeNonzeroLengthText('');",
                    'mustBeNonzeroLengthText(["a",""]);',
                    "mustBeNonzeroLengthText({'a',''});",
                    "mustBeNonzeroLengthText(3);",
                    "mustBeNonzeroLengthText([1 2]);",
                    "mustBeNonzeroLengthText(string(missing));",
                    "mustBeNonzeroLengthText({'a',3});",
                    "mustBeNonzeroLengthText();"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


class TestMustBeFileFolder257(unittest.TestCase):
    def test_must_be_file(self):
        env(f"mustBeFile({q(MR_PY)});"
            f'mustBeFile("{MR_PY}");')
        for src in (f"mustBeFile({q(HERE)});",          # a folder
                    f"mustBeFile({q(MR_PY + '.nope')});",
                    "mustBeFile('');",
                    "mustBeFile(3);",
                    # documented single path only (mustBeFolder
                    # is the one that documents several)
                    f"mustBeFile({{'{MR_PY}'}});",
                    f'mustBeFile(["{MR_PY}","{MR_PY}"]);'):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_must_be_folder(self):
        env(f"mustBeFolder({q(HERE)});"
            f'mustBeFolder("{HERE}");'
            f"mustBeFolder({{'{HERE}','{HERE}'}});"
            f'mustBeFolder(["{HERE}","{HERE}"]);')
        for src in (f"mustBeFolder({q(MR_PY)});",       # a file
                    f"mustBeFolder({q(HERE + '/nope257')});",
                    f"mustBeFolder({{'{HERE}','{MR_PY}'}});",
                    "mustBeFolder(3);",
                    "mustBeFolder('');"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_returns_nothing(self):
        e = env(f"a=mustBeFile({q(MR_PY)});"
                f"b=mustBeFolder({q(HERE)});"
                "c=mustBeNonzeroLengthText('x');"
                "n=numel(a)+numel(b)+numel(c);")
        self.assertEqual(e["n"].tolist(), [[0]])


class TestCataloguedRejections257(unittest.TestCase):
    def test_arguments_block_not_generic(self):
        # Step 361 pin update: mr.py's _run_validator now
        # delegates mustBeFile/mustBeFolder/
        # mustBeNonzeroLengthText/mustBeUnderlyingType to the
        # documented validators, so arguments-block use works
        # (documented MATLAB behaviour) and still rejects bad
        # input; the step-257 catalogue rejection is closed.
        for name, call in (("mustBeFile", f"f({q(MR_PY)})"),
                           ("mustBeFolder", f"f({q(HERE)})"),
                           ("mustBeNonzeroLengthText", "f('x')"),
                           ("mustBeUnderlyingType(input,'double')",
                            "f(3)")):
            src = ("function y=f(input)\narguments\n"
                   f" input {{{name}}}\nend\ny=input;\nend\n"
                   f"r={call}")
            run_source(src)  # must not raise
        src = ("function y=f(input)\narguments\n"
               " input {mustBeFile}\nend\ny=input;\nend\n"
               f"r=f({q(HERE)})")  # a folder is not a file
        with self.assertRaises(EvalError):
            run_source(src)


if __name__ == "__main__":
    unittest.main()
