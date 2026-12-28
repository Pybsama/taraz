#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for saturating integer arithmetic (Plan-2 step 233,
Lane 1; COMPAT D11).

MATLAB contract (MathWorks, "Arithmetic Operations on Integer
Data Types" / integers page): arithmetic on an integer-class
value stays in that class and saturates at the class range
(uint8(255)+1 is uint8 255, not 256 and not 0).  An integer
array combines only with the same integer class or with a
scalar double; for the scalar-double case MATLAB computes in
double (80-bit extended for 64-bit classes) and converts back,
rounding to nearest, halves away from zero, NaN to 0 -- so
uint8(10)*1.5 is 15 and integer division rounds (uint8(7)./2
is 4, int8(-7)./2 is -4).  Mixed integer classes, a single
operand, a non-scalar double, a logical or a complex operand
are errors.  Matrix operators are only partly supported for
integer classes: mtimes needs a scalar on one side, mrdivide
needs a scalar denominator, mldivide a scalar left operand,
mpower a scalar base; otherwise MATLAB errors.

Before this step every case below widened to double (scalar
fast path / numpy promotion) or wrapped (uint8 array + uint8
array), per the COMPAT D11 probe.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def check(case, src, dtype, values):
    v = env(src)["x"]
    case.assertEqual(v.dtype.name, dtype, msg=src)
    case.assertEqual(v.tolist(), values, msg=src)


class TestSaturateSameClass233(unittest.TestCase):
    def test_add_sub_mul(self):
        check(self, "x=uint8(255)+uint8(1);", "uint8", [[255]])
        check(self, "x=uint8([255 200])+uint8([1 100]);",
              "uint8", [[255, 255]])
        check(self, "x=int8(-128)-int8(1);", "int8", [[-128]])
        check(self, "x=uint8(5)-uint8(10);", "uint8", [[0]])
        check(self, "x=uint8(200).*uint8(2);", "uint8", [[255]])
        check(self, "x=int16(30000)+int16(10000);",
              "int16", [[32767]])
        check(self, "x=int32(-2000000000)-int32(2000000000);",
              "int32", [[-2147483648]])
        check(self, "x=uint32(4000000000)+uint32(1000000000);",
              "uint32", [[4294967295]])

    def test_broadcast_and_empty(self):
        check(self, "x=uint8([1;2])+uint8([10 20]);",
              "uint8", [[11, 21], [12, 22]])
        v = env("x=uint8([])+1;")["x"]
        self.assertEqual(v.dtype.name, "uint8")
        self.assertEqual(v.shape, (0, 0))

    def test_64bit_exact(self):
        check(self, "x=intmax('uint64')+uint64(1);",
              "uint64", [[18446744073709551615]])
        check(self, "x=intmin('int64')-int64(1);",
              "int64", [[-9223372036854775808]])
        # exact past 2^53: no double round-trip may occur
        check(self, "x=(intmax('int64')-int64(1))+int64(1);",
              "int64", [[9223372036854775807]])
        check(self, "x=intmax('uint64')./uint64(2);",
              "uint64", [[9223372036854775808]])
        check(self, "x=int64(-1).^-2;", "int64", [[1]])
        check(self, "x=int64(-1).^-1;", "int64", [[-1]])


class TestScalarDouble233(unittest.TestCase):
    def test_saturate_both_sides(self):
        check(self, "x=uint8(255)+1;", "uint8", [[255]])
        check(self, "x=1+uint8(255);", "uint8", [[255]])
        check(self, "x=int8(-128)-1;", "int8", [[-128]])
        check(self, "x=1-uint8(5);", "uint8", [[0]])
        check(self, "x=uint8([200 100])*2;", "uint8",
              [[255, 200]])
        check(self, "x=2*uint8([200 100]);", "uint8",
              [[255, 200]])

    def test_compute_in_double_then_convert(self):
        # documented: element-wise double arithmetic, then
        # convert back (round nearest, halves away, NaN -> 0)
        check(self, "x=uint8(10).*1.5;", "uint8", [[15]])
        check(self, "x=int8(5)+2.7;", "int8", [[8]])
        check(self, "x=uint8(200)+0.4;", "uint8", [[200]])
        check(self, "x=uint8(200)+0.5;", "uint8", [[201]])
        check(self, "x=uint8(255)+0.4;", "uint8", [[255]])
        check(self, "x=uint8(5)+NaN;", "uint8", [[0]])
        check(self, "x=uint8(5)+Inf;", "uint8", [[255]])
        check(self, "x=uint8(5)-Inf;", "uint8", [[0]])


class TestDivisionPowerUnary233(unittest.TestCase):
    def test_division_rounds_and_saturates(self):
        check(self, "x=uint8(7)./uint8(2);", "uint8", [[4]])
        check(self, "x=uint8(7)./2;", "uint8", [[4]])
        check(self, "x=int8(-7)./2;", "int8", [[-4]])
        check(self, "x=int8(7)./int8(-2);", "int8", [[-4]])
        check(self, "x=2.\\uint8(7);", "uint8", [[4]])
        check(self, "x=uint8([255 1]).\\uint8([2 2]);",
              "uint8", [[0, 2]])
        check(self, "x=uint8(7)/2;", "uint8", [[4]])
        check(self, "x=2\\uint8(7);", "uint8", [[4]])
        check(self, "x=3/uint8(10);", "uint8", [[0]])
        check(self, "x=uint8(10)\\3;", "uint8", [[0]])
        check(self, "x=uint8(5)./uint8(0);", "uint8", [[255]])
        check(self, "x=uint8(0)./uint8(0);", "uint8", [[0]])
        check(self, "x=int8(-5)./0;", "int8", [[-128]])

    def test_power(self):
        check(self, "x=uint8(2).^uint8(8);", "uint8", [[255]])
        check(self, "x=uint8(2).^8;", "uint8", [[255]])
        check(self, "x=2.^uint8(8);", "uint8", [[255]])
        check(self, "x=uint8(5).^-1;", "uint8", [[0]])
        check(self, "x=uint8(2)^-1;", "uint8", [[1]])
        check(self, "x=int8(-2).^3;", "int8", [[-8]])
        check(self, "x=int8(-2)^2;", "int8", [[4]])
        check(self, "x=uint8(2)^8;", "uint8", [[255]])

    def test_unary(self):
        check(self, "x=-uint8(5);", "uint8", [[0]])
        check(self, "x=-int8(-128);", "int8", [[127]])
        check(self, "x=+uint8(5);", "uint8", [[5]])
        check(self, "x=-uint8([0 5]);", "uint8", [[0, 0]])
        check(self, "x=-int16([5 -5]);", "int16", [[-5, 5]])
        # 64-bit unary minus saturates too; it must not wrap
        # (numpy scalar negation wraps, caught by probing)
        check(self, "x=-uint64(5);", "uint64", [[0]])
        check(self, "x=-intmin('int64');", "int64",
              [[9223372036854775807]])
        check(self, "x=uminus(intmin('int64'));", "int64",
              [[9223372036854775807]])
        check(self, "x=-uint64([0 5]);", "uint64", [[0, 0]])


class TestMatrixOpsAndErrors233(unittest.TestCase):
    def test_mtimes_scalar_scaling(self):
        check(self, "x=uint8([200 200])*uint8(2);",
              "uint8", [[255, 255]])
        # a double matrix scaled by an integer scalar stays
        # double (mtimes scalar rule)
        check(self, "x=[100 200]*uint8(2);", "float64",
              [[200.0, 400.0]])
        check(self, "x=uint8(2)*[100 200];", "float64",
              [[200.0, 400.0]])

    def test_unsupported_combinations_error(self):
        for src in (
                "x=uint8(255)+int16(1);",      # mixed classes
                "x=uint8(255)+single(1);",     # single operand
                "x=[1 2]+uint8(1);",           # double array
                "x=uint8([1 2])+[1 2];",       # double array
                "x=uint8(2).*[1 2];",          # double array
                "x=true+int32(1);",            # logical operand
                "x=uint8(1)+(1+1i);",          # complex operand
                "x=uint8([200 200])*uint8([2;2]);",  # mtimes
                "x=uint8([1 2])/uint8([1 1]);",      # mrdivide
                "x=uint8([1;2])\\uint8([1;2]);",     # mldivide
                "x=uint8([1 2;3 4])^2;",             # mpower
        ):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_function_forms_share_semantics(self):
        check(self, "x=plus(uint8(255),1);", "uint8", [[255]])
        check(self, "x=times(uint8(200),uint8(2));",
              "uint8", [[255]])
        check(self, "x=uminus(uint8(5));", "uint8", [[0]])
        check(self, "x=mrdivide(uint8(7),2);", "uint8", [[4]])
        check(self, "x=mldivide(2,uint8(7));", "uint8", [[4]])
        check(self, "x=power(uint8(2),8);", "uint8", [[255]])
        check(self, "x=mpower(uint8(2),8);", "uint8", [[255]])
        check(self, "x=mtimes(uint8([200 200]),2);",
              "uint8", [[255, 255]])


class TestComparisonsUnchanged233(unittest.TestCase):
    def test_comparisons_and_logical(self):
        check(self, "x=uint8(255)==255;", "bool", [[True]])
        check(self, "x=uint8(255)>254;", "bool", [[True]])
        check(self, "x=uint8(5)>int16(3);", "bool", [[True]])
        check(self, "x=intmax('uint64')>intmax('int64');",
              "bool", [[True]])
        check(self, "x=uint8([1 0])&uint8([1 1]);", "bool",
              [[True, False]])
        check(self, "x=~uint8(0);", "bool", [[True]])

    def test_double_arithmetic_unchanged(self):
        check(self, "x=1+2;", "float64", [[3.0]])
        check(self, "x=[1 2].*[3 4];", "float64", [[3.0, 8.0]])
        check(self, "x=-5;", "float64", [[-5.0]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
