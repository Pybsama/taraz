#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 494 Fixed-Point Designer core (Lane 2).  The
families named in the lane brief were all built; candidate
checks (antenna, phased array, deep learning, satellite, UAV,
medical imaging, parallel, instrument) left the fixed-point
core genuinely absent: all 39 built names were missing from
mr.BUILTINS at lane start (3,772 builtins).  Differential fuzz
(three seeds 494494, 2718, 42) vs an independent exact-rational
reference in fuzz_494.py: 1,736 cases, 26,251 elements, 26,251
mismatches before (absence) to 0 after.  Twelve undocumented
candidate names were rejected.  Occupied double/eps/range/
num2hex/hex2num dispatch, struct-not-class semantics, missing
fi arithmetic, quantizer state, extra fields, char-matrix
representations, global fimath/fipref persistence and
beyond-double stored integers were catalogued D1-D8 in
fuzz494-fa.md.  Step 497 (ext_compat497.py, compat497-fa.md)
closed D1 and D4 and half-closed D2, D3 and D7, so those
pins below are plain assertions now; D5, D6 and D8 remain
expectedFailure for the reasons in their comments.
"""
import unittest

import numpy as np

import mr

NAMES = ("fi sfi ufi fimath numerictype quantizer fipref isfi "
         "isfimath isquantizer isfipref isfimathlocal issigned "
         "isfixed isscalingbinarypoint isslopebiasscaled "
         "setfimath removefimath quantize quantizenumeric "
         "num2bin bin2num num2int int2num storedInteger "
         "storedIntegerToDouble int lsb bin hex oct dec sdec "
         "lowerbound upperbound getlsb getmsb wordlength "
         "fractionlength").split()
REJECTED = ("fiObject fimathObject numerictypeObject "
            "quantizerObject isFi isFimath storedinteger "
            "lowerBound sFi quantise quantizenumber "
            "bin2number").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestFixedPoint494(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_examples(self):
        # MathWorks fi examples: fi(pi) f=13, fi(pi,0) f=14,
        # fi(pi,1,8) f=5 value 3.1562, fi(pi,1,8,3)=3.125,
        # fi(pi,1,16,3,2)=2, fi() signed 16/15 empty
        e = env("a=fi(pi);f1=a.FractionLength;"
                "b=fi(pi,0);f2=b.FractionLength;"
                "c=fi(pi,1,8);f3=c.FractionLength;d3=c.Data;"
                "d=fi(pi,1,8,3);d4=d.Data;s4=storedInteger(d);"
                "g=fi(pi,1,16,3,2);d5=g.Data;"
                "e0=fi();f0=e0.FractionLength;w0=e0.WordLength;"
                "sz=size(e0.Data);")
        got = [arr(e, k)[0, 0] for k in
               "f1 f2 f3 d3 d4 s4 d5 f0 w0".split()]
        self.assertEqual(got, [13, 14, 5, 3.15625, 3.125, 25,
                               2, 15, 16])
        np.testing.assert_allclose(arr(e, "sz"), [[0, 0]])

    def test_documented_defaults(self):
        e = env("T=numerictype();tw=T.WordLength;"
                "tf=T.FractionLength;"
                "F=fimath();mp=F.MaxProductWordLength;"
                "pw=F.ProductWordLength;pf=F.ProductFractionLength;"
                "q=quantizer();fmt=q.Format;"
                "P=fipref();a=fi(-0.5,1,3,1);bn=bin(a);"
                "si=storedInteger(a);l=lsb(a);")
        got = [arr(e, k)[0, 0] for k in
               "tw tf mp pw pf si l".split()]
        self.assertEqual(got, [16, 15, 65535, 32, 30, -1, 0.5])
        np.testing.assert_allclose(arr(e, "fmt"), [[16, 15]])
        self.assertEqual(e["F"].data[0][0]["RoundingMethod"],
                         "Nearest")
        self.assertEqual(e["F"].data[0][0]["OverflowAction"],
                         "Saturate")
        self.assertEqual(e["q"].data[0][0]["RoundMode"], "floor")
        self.assertEqual(e["P"].data[0][0]["NumberDisplay"],
                         "RealWorldValue")
        self.assertEqual(e["bn"], "111")

    def test_rounding_overflow_and_bounds(self):
        # nearest tie to +Inf, convergent tie to even, wrap
        e = env("y1=quantizenumeric(0.75,1,8,1,'nearest');"
                "y2=quantizenumeric(1.25,1,8,1,'convergent');"
                "y3=quantizenumeric(9,1,4,0,'nearest','wrap');"
                "y4=quantizenumeric(9,1,4,0);"
                "lb=lowerbound(numerictype(1,8,3));lbd=lb.Data;"
                "ub=upperbound(numerictype(1,8,3));ubd=ub.Data;"
                "q=quantizer('fixed','floor','saturate',[3 2]);"
                "x=bin2num(q,'111');b=num2bin(q,-0.25);")
        got = [arr(e, k)[0, 0] for k in
               "y1 y2 y3 y4 lbd ubd x".split()]
        self.assertEqual(got, [1.0, 1.0, -7.0, 7.0, -16.0,
                               15.875, -0.25])
        self.assertEqual(e["b"], "111")

    def test_invalid(self):
        for src in (
                "a=fi(pi,1,1,0);",
                "a=fi(pi,2,8,3);",
                "a=fi(inf);",
                "F=fimath('RoundingMethod','Bankers');",
                "q=quantizer('fixed','floor','saturate',[4 4]);",
                "y=quantizenumeric(pi,1,8,3,'bankers');",
                "s=storedInteger(fi(1,0,65,0));"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1 closed step 497: double/eps/range/num2hex/hex2num/
    # realmax/realmin/cast/rescale dispatch on fi/quantizer
    def test_d1_occupied_dispatch(self):
        e = env("a=fi(pi,1,8,3);x=double(a);")
        self.assertEqual(arr(e, "x")[0, 0], 3.125)

    # D2 half-closed step 497: class/isa/size/transpose and
    # requantizing property assignment; still struct-backed
    def test_d2_class(self):
        e = env("a=fi(pi,1,8,3);x=class(a);")
        self.assertEqual(e["x"], "fi")

    # D3 half-closed step 497: fi +,-,*,.* with ProductMode/
    # SumMode rules; division and power error by name
    def test_d3_arithmetic(self):
        e = env("a=fi(1,1,8,3);b=fi(2,1,8,3);c=a+b;"
                "x=isfi(c);")
        self.assertTrue(bool(arr(e, "x")[0, 0]))

    # D4 closed step 497: quantizer state updates in place
    def test_d4_quantizer_state(self):
        e = env("q=quantizer([4 3]);y=quantize(q,100);"
                "x=q.NOverflows;")
        self.assertEqual(arr(e, "x")[0, 0], 1.0)

    # D5 half-closed step 497: float/scaled-double/boolean
    # numerictype built, but extra fields (Data, StoredInteger,
    # FixedKind, HasLocalFimath) remain because fuzz_494.py
    # measures Data, and float quantizer quantization stays
    # invalid per that fuzz contract
    @unittest.expectedFailure
    def test_d5_extra_fields(self):
        e = env("a=fi(pi,1,8,3);x=isfield(a,'Data');")
        self.assertFalse(bool(arr(e, "x")[0, 0]))

    # D6 half-closed step 497: exact Value and data/int
    # properties, but the core has no multi-row char matrix,
    # so bin/hex/oct/dec of fi arrays stay cell columns
    @unittest.expectedFailure
    def test_d6_char_matrix(self):
        e = env("a=fi([1 2],1,8,0);b=bin(a);x=size(b);")
        np.testing.assert_allclose(arr(e, "x"), [[2, 8]])

    # D7 half-closed step 497: globalfimath family, session
    # fipref and DataTypeOverride built; no on-disk persistence
    def test_d7_global_fimath(self):
        e = env("x=exist('globalfimath');")
        self.assertEqual(arr(e, "x")[0, 0], 5.0)

    # D8 half-closed step 497: unitquantize/assignmentquantizer/
    # exponentlength/exponentbias/tostring built and explicit
    # wide construction is exact, but this pin cannot pass:
    # 2^54+1 is rounded to 2^54 as a double before fi sees it,
    # in MATLAB too
    @unittest.expectedFailure
    def test_d8_beyond_double(self):
        e = env("a=fi(2^54+1,0,60,0);b=bin(a);x=b(end);")
        self.assertEqual(e["x"], "1")


if __name__ == "__main__":
    unittest.main()
