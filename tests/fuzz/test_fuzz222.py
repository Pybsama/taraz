#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 222 guard: logical / bitwise / integer-class.

Witness: fuzz_222.py, seeded differential fuzz against
the documented MathWorks contract implemented
independently in the harness -- 1,780 cases on each of
seeds 222222/2718/42, mismatches 462/471/458
(1,391/5,340) before ext_fuzz222.py implemented the
absent class conversions (uint8..int64/single), cast,
intmin, isnumeric/isinteger/isfloat, swapbytes and
typecast, 144/153/148 (445/5,340) after.  The bitwise
and logical core is exact (bit pair/shift/cmp/get/set,
and/or/xor/not/logical/true/false, & | ~, all/any
ordinary forms, error contract: 0 mismatches); every
remaining mismatch is a defect in mr.py that an ext
module cannot override (the loader raises on a name
collision), classified in ext_fuzz222.py.

TestLogicalBitwiseGreen pins the correct behaviour,
including the names implemented in ext_fuzz222.py.
TestCoreDefects222 encodes the correct MATLAB behaviour
per defect class (red until the coordinator patches
mr.py):
  1. all/any 'all' and vecdim forms.
  2. all/any empty-shape reduction.
  3. intmax class argument; bare intmin call.
  4. class/isa on typed values.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


class TestLogicalBitwiseGreen(unittest.TestCase):
    def test_bit_family(self):
        e = env("x=bitand([6 7],[3 1]);")
        self.assertEqual(e["x"].tolist(), [[2.0, 1.0]])
        e = env("x=bitxor(-1,0,'int8');")
        self.assertEqual(e["x"].tolist(), [[-1.0]])
        e = env("x=bitshift(-8,-2,'int8');")
        self.assertEqual(e["x"].tolist(), [[-2.0]])
        e = env("x=bitshift(1,8,'uint8');")
        self.assertEqual(e["x"].tolist(), [[0.0]])
        e = env("x=bitcmp(5,'uint8');")
        self.assertEqual(e["x"].tolist(), [[250.0]])
        e = env("x=bitcmp(5,4);")
        self.assertEqual(e["x"].tolist(), [[10.0]])
        e = env("x=bitget(6,[1 2 3]);")
        self.assertEqual(e["x"].tolist(), [[0.0, 1.0, 1.0]])
        e = env("x=bitset(5,2,0);")
        self.assertEqual(e["x"].tolist(), [[5.0]])

    def test_logical_family(self):
        e = env("x=and([1 0 NaN],1);")
        self.assertEqual(e["x"].tolist(),
                         [[True, False, True]])
        e = env("x=xor([1 0],[1 1]);")
        self.assertEqual(e["x"].tolist(), [[False, True]])
        e = env("x=~[1 0 NaN];")
        self.assertEqual(e["x"].tolist(),
                         [[False, True, False]])
        e = env("x=logical([0 2 Inf]);")
        self.assertEqual(e["x"].tolist(),
                         [[False, True, True]])
        e = env("x=true(0,3);")
        self.assertEqual(e["x"].shape, (0, 3))
        e = env("x=all([1 1;0 1]);")
        self.assertEqual(e["x"].tolist(), [[False, True]])
        e = env("x=any([0 0;0 1],2);")
        self.assertEqual(e["x"].tolist(), [[False], [True]])
        e = env("x=all([]);")
        self.assertEqual(e["x"].tolist(), [[True]])

    def test_class_conversions(self):
        e = env("x=uint8([2.5 -2.5 300 NaN Inf]);")
        self.assertEqual(e["x"].dtype.name, "uint8")
        self.assertEqual(e["x"].tolist(),
                         [[3, 0, 255, 0, 255]])
        e = env("x=int8([-2.5 127.5 -300]);")
        self.assertEqual(e["x"].tolist(), [[-3, 127, -128]])
        e = env("x=uint64(Inf);")
        self.assertEqual(e["x"].tolist(),
                         [[18446744073709551615]])
        e = env("x=single(0.1);")
        self.assertEqual(e["x"].dtype.name, "float32")
        self.assertEqual(e["x"].tolist(),
                         [[float(np.float32(0.1))]])
        e = env("x=uint8('A');")
        self.assertEqual(e["x"].tolist(), [[65]])
        e = env("x=cast(300,'uint8');")
        self.assertEqual(e["x"].tolist(), [[255]])
        e = env("x=cast([0 1],'logical');")
        self.assertEqual(e["x"].tolist(), [[False, True]])
        e = env("x=intmin('int8');")
        self.assertEqual(e["x"].dtype.name, "int8")
        self.assertEqual(e["x"].tolist(), [[-128]])
        e = env("x=intmin();")
        self.assertEqual(e["x"].tolist(), [[-2147483648]])

    def test_predicates_swap_typecast(self):
        for src, exp in (
                ("x=isnumeric(1);", True),
                ("x=isnumeric(true);", False),
                ("x=isnumeric('a');", False),
                ("x=isinteger(uint8(1));", True),
                ("x=isinteger(1);", False),
                ("x=isfloat(single(1));", True),
                ("x=isfloat(uint8(1));", False)):
            self.assertEqual(env(src)["x"].tolist(), [[exp]],
                             msg=src)
        e = env("x=swapbytes(uint16(1));")
        self.assertEqual(e["x"].dtype.name, "uint16")
        self.assertEqual(e["x"].tolist(), [[256]])
        e = env("x=typecast(uint8([1 0 0 0]),'uint32');")
        self.assertEqual(e["x"].dtype.name, "uint32")
        self.assertEqual(e["x"].tolist(), [[1]])
        e = env("x=typecast(1,'uint8');")
        self.assertEqual(e["x"].shape, (1, 8))
        self.assertEqual(e["x"].tolist()[0][:2], [0, 0])

    def test_error_contract(self):
        for src in ("x=bitand(6.5,3);",
                    "x=bitand(256,1,'uint8');",
                    "x=bitget(6,9,'uint8');",
                    "x=all([1 2],0);",
                    "x=logical(NaN);",
                    "x=uint8(1,2);",
                    "x=cast(1,'bogus');",
                    "x=intmin('bogus');",
                    "x=swapbytes('a');",
                    "x=typecast(uint8([1 2 3]),'uint16');"):
            with self.assertRaises(mr.EvalError, msg=src):
                mr.run_source(src)


class TestCoreDefects222(unittest.TestCase):
    def test_1_all_any_all_vecdim(self):
        e = env("x=all([1 1;1 0],'all');")
        self.assertEqual(e["x"].tolist(), [[False]])
        e = env("x=any([0 0;0 1],[1 2]);")
        self.assertEqual(e["x"].tolist(), [[True]])

    def test_2_all_any_empty_shape(self):
        e = env("x=all(zeros(0,3));")
        self.assertEqual(e["x"].tolist(),
                         [[True, True, True]])
        e = env("x=any(zeros(3,0));")
        self.assertEqual(e["x"].shape, (1, 0))

    def test_3_intmax_argument_bare_intmin(self):
        e = env("x=intmax('uint8');")
        self.assertEqual(e["x"].tolist(), [[255]])
        e = env("x=intmin;")
        self.assertEqual(e["x"].tolist(), [[-2147483648]])

    def test_4_class_isa_typed(self):
        self.assertEqual(env("x=class(uint8(1));")["x"],
                         "uint8")
        self.assertEqual(env("x=class(single(1));")["x"],
                         "single")
        e = env("x=isa(uint8(1),'uint8');")
        self.assertEqual(e["x"].tolist(), [[True]])
        e = env("x=isa(single(1),'single');")
        self.assertEqual(e["x"].tolist(), [[True]])


if __name__ == "__main__":
    unittest.main()
