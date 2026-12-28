#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for isnumeric / isfloat / isinteger / issymmetric /
ishermitian / isbanded / isdiag / istril / istriu / isfile /
isfolder / isvarname / iskeyword / namelengthmax
(Plan-2 step 221, Lane 1).

All fourteen were undefined in Taraz (probed 2026-12-24;
synchronize/retime/withtol and the dictionary family
already exist, so this is* predicate family was the
genuine gap).  Taraz has no single/integer class yet, so
isfloat is true exactly for double (incl. sparse/gpuArray
underlying double) and isinteger is false for every value
Taraz can currently hold -- stated, not hidden.

Reference values are the MathWorks documented examples /
semantics (pages read 2026-12-24):
- isnumeric page: isnumeric(2) -> 1; an Inf/NaN array is
  still numeric -> 1; a cell array containing numbers
  -> 0.  Numeric types are the integer classes, single
  and double; logical/char/string are not numeric.
- ishermitian page: A = [1 0 1i; 0 1 0; 1i 0 1] -> 0
  (equal to A.' but not A'); after A(3,1) = -1i -> 1;
  [-1i -1 1-i; 1 -1i -1; -1-i 1 -1i] with 'skew' -> 1;
  a non-square input -> 0.
- issymmetric: A = A.' (transpose, no conjugation);
  'skew' tests A = -A.'; 'nonskew' is the default;
  non-square -> 0.
- isbanded page: A = [2 3 0 0 0; 1 -2 -3 0 0; 0 -1 2 3 0;
  0 0 1 -2 -3; 0 0 0 -1 2] is tridiagonal, so
  isbanded(A,1,1) -> 1 and isbanded(A,0,1) -> 0;
  [1 0 0 0 0; 2 1 0 0 0; 3 2 1 0 0] within (2,0);
  >2-D input -> 0; lower/upper are nonnegative integers.
- isdiag/istril/istriu pages: isdiag(eye) -> 1;
  istril(tril(magic(5))) -> 1; istriu(triu(magic(5)))
  -> 1; zeros(5) is both upper and lower triangular;
  a diagonal matrix is both; >2-D input -> 0.
- isfile/isfolder: true only for an existing file /
  folder at the given path (relative to the current
  folder, no search-path lookup); a string/cell array
  of paths gives a logical array of the same size.
- isvarname / Variable Names page: 'x6', 'lastValue',
  'n_factorial' valid; '6x', 'end', 'n!' invalid; a
  name longer than namelengthmax is invalid.
- iskeyword page: iskeyword('while') -> 1,
  iskeyword('myStr') -> 0, iskeyword with no input
  returns the 20x1 cell array of all MATLAB keywords.
- namelengthmax: 63.
"""
import os
import tempfile
import unittest

import numpy as np

from mr import EvalError, run_source


def env(src):
    return run_source(src).env


def tf(v):
    a = np.asarray(v)
    assert a.dtype == bool, f"not logical: {v!r}"
    return a.tolist()


class TestTypePredicates221(unittest.TestCase):
    def test_isnumeric_documented(self):
        e = env("a = isnumeric(2);"
                "b = isnumeric([1/0 log(0) 1e1000]);"
                "c = isnumeric({[1 2] -4; 2 1});"
                "d = isnumeric(true); e = isnumeric('x');"
                'f = isnumeric("x"); g = isnumeric(1+2i);'
                "h = isnumeric([]);"
                "i = isnumeric(sparse(eye(2)));"
                "j = isnumeric(struct('x',1));"
                "k = isnumeric(datetime(2024,1,1));"
                "l = isnumeric(gpuArray([1 2]));")
        self.assertEqual(
            [tf(e[k])[0][0] for k in "abcdefghijkl"],
            [True, True, False, False, False, False,
             True, True, True, False, False, True])

    def test_isfloat_isinteger(self):
        e = env("a = isfloat(2.5); b = isfloat(true);"
                "c = isfloat('x'); d = isinteger(2);"
                "e = isinteger(true); f = isinteger([]);"
                "g = isfloat(sparse(eye(2)));")
        self.assertEqual([tf(e[k]) for k in "abcdefg"],
                         [[[True]], [[False]], [[False]],
                          [[False]], [[False]], [[False]],
                          [[True]]])


class TestMatrixPredicates221(unittest.TestCase):
    def test_issymmetric_and_skew(self):
        e = env("a = issymmetric([1 2; 2 1]);"
                "b = issymmetric([1 2; 3 1]);"
                "c = issymmetric([0 2; -2 0], 'skew');"
                "d = issymmetric([0 2; -2 0]);"
                "e = issymmetric([1 2 3; 2 1 4]);"
                "f = issymmetric([1 1i; 1i 1]);"
                "g = issymmetric([1 2; 2 1], 'nonskew');"
                "h = issymmetric(sparse([1 2; 2 1]));"
                "i = issymmetric([]);"
                "j = issymmetric([1 2; 2+1e-12 1]);")
        self.assertEqual(
            [tf(e[k]) for k in "abcdefghij"],
            [[[True]], [[False]], [[True]], [[False]],
             [[False]], [[True]], [[True]], [[True]],
             [[True]], [[False]]])

    def test_ishermitian_documented(self):
        e = env("A = [1 0 1i; 0 1 0; 1i 0 1];"
                "a = ishermitian(A); A(3,1) = -1i;"
                "b = ishermitian(A);"
                "c = ishermitian([-1i -1 1-i; 1 -1i -1;"
                "                 -1-i 1 -1i], 'skew');"
                "d = ishermitian([1 2 3; 2 1 4]);"
                "e = ishermitian([1 2; 2 1]);")
        self.assertEqual([tf(e[k]) for k in "abcde"],
                         [[[False]], [[True]], [[True]],
                          [[False]], [[True]]])

    def test_isbanded_documented(self):
        e = env("A = [2 3 0 0 0; 1 -2 -3 0 0; 0 -1 2 3 0;"
                "     0 0 1 -2 -3; 0 0 0 -1 2];"
                "a = isbanded(A,1,1); b = isbanded(A,0,1);"
                "c = isbanded(A,1,0);"
                "B = [1 0 0 0 0; 2 1 0 0 0; 3 2 1 0 0];"
                "d = isbanded(B,2,0); e = isbanded(B,1,0);"
                "f = isbanded(ones(2,2,2),1,1);"
                "g = isbanded(sparse(A),1,1);")
        self.assertEqual(
            [tf(e[k]) for k in "abcdefg"],
            [[[True]], [[False]], [[False]], [[True]],
             [[False]], [[False]], [[True]]])

    def test_isdiag_istril_istriu_documented(self):
        e = env("a = isdiag(eye(3));"
                "b = isdiag([1 1; 0 1]);"
                "c = istril(tril(magic(5)));"
                "d = istriu(triu(magic(5)));"
                "e = istril(zeros(5)); f = istriu(zeros(5));"
                "g = istril(diag([1 2 3]));"
                "h = istriu(diag([1 2 3]));"
                "i = isdiag(ones(2,2,2));"
                "j = istril([1 1; 0 1]);"
                "k = istriu([1 0; 1 1]);"
                "l = isdiag(sparse(eye(2)));")
        self.assertEqual(
            [tf(e[k]) for k in "abcdefghijkl"],
            [[[True]], [[False]], [[True]], [[True]],
             [[True]], [[True]], [[True]], [[True]],
             [[False]], [[False]], [[False]], [[True]]])

    def test_matrix_predicate_errors(self):
        for src in ("a = issymmetric([1 2; 2 1], 'bogus');",
                    "a = ishermitian(eye(2), 3);",
                    "a = isbanded(eye(2), -1, 0);",
                    "a = isbanded(eye(2), 0.5, 0);",
                    "a = isdiag('abc');",
                    "a = isnumeric(1, 2);"):
            with self.assertRaises(EvalError, msg=src):
                env(src)


class TestFileAndNamePredicates221(unittest.TestCase):
    def test_isfile_isfolder(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "data.txt")
            with open(f, "w") as fh:
                fh.write("x")
            missing = os.path.join(d, "nope.txt")
            e = env(f"a = isfile('{f}');"
                    f"b = isfolder('{f}');"
                    f"c = isfolder('{d}');"
                    f"d = isfile('{d}');"
                    f"e = isfile('{missing}');"
                    f'f = isfile(["{f}" "{missing}"]);'
                    f"g = isfolder({{ '{d}', '{f}' }});")
            self.assertEqual(
                [tf(e[k]) for k in "abcde"],
                [[[True]], [[False]], [[True]],
                 [[False]], [[False]]])
            self.assertEqual(tf(e["f"]), [[True, False]])
            self.assertEqual(tf(e["g"]), [[True, False]])

    def test_isvarname_documented(self):
        long_ok = "a" * 63
        long_bad = "a" * 64
        e = env("a = isvarname('x6');"
                "b = isvarname('lastValue');"
                "c = isvarname('n_factorial');"
                "d = isvarname('6x');"
                "e = isvarname('end');"
                "f = isvarname('n!');"
                "g = isvarname('');"
                "h = isvarname('_x');"
                f"i = isvarname('{long_ok}');"
                f"j = isvarname('{long_bad}');"
                'k = isvarname("valid1");')
        self.assertEqual(
            [tf(e[k]) for k in "abcdefghijk"],
            [[[True]]] * 3 + [[[False]]] * 5
            + [[[True]], [[False]], [[True]]])

    def test_iskeyword_and_namelengthmax(self):
        e = env("a = iskeyword('while');"
                "b = iskeyword('myStr');"
                "k = iskeyword;"
                "l = namelengthmax;")
        self.assertEqual(tf(e["a"]), [[True]])
        self.assertEqual(tf(e["b"]), [[False]])
        words = [row[0] for row in e["k"].data]
        self.assertEqual(len(words), 20)
        for w in ("break", "classdef", "end", "for",
                  "function", "parfor", "spmd", "while"):
            self.assertIn(w, words)
        self.assertEqual(float(np.asarray(e["l"]).ravel()[0]),
                         63.0)


if __name__ == "__main__":
    unittest.main()
