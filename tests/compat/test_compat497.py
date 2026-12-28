#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 497 Fixed-Point Designer compatibility
closures (Lane 1).

Closes D1 (double/eps/range/num2hex/hex2num/realmax/realmin/
cast/rescale dispatch on fi and quantizer) and D4 (quantizer
state updated in place by quantize, documented reset values
Max=-realmax and Min=realmax, reset/resetlog/maxlog/minlog/
noverflows/nunderflows/noperations) from fuzz494-fa.md, per
the official MathWorks pages read 2026-12-26.  Half-closes
D2 (class/isa/size/transpose/property assignment with
requantization; struct-backed, no element indexing or fi
concatenation), D3 (fi addition/subtraction/multiplication/
comparison/unary minus/abs with FullPrecision, KeepLSB,
KeepMSB, SpecifyPrecision, CastBeforeSum and fimath caps;
division, power and slope-bias arithmetic error by name),
D5 (double/single/boolean/scaled-double numerictype and fi
on them; Data/StoredInteger/FixedKind/HasLocalFimath fields
remain because fuzz_494.py measures Data, and float
quantizer quantization stays invalid per that fuzz contract),
D6 (exact Value and documented data/int properties; multi-row
char matrices do not exist in the core, so array bin stays a
cell column), D7 (globalfimath/resetglobalfimath/
removeglobalfimathpref/savefipref, session fipref and
DataTypeOverride effect; no on-disk persistence) and D8
(unitquantize/assignmentquantizer/exponentlength/
exponentbias/tostring and exact stored integers beyond 53
bits in explicit construction and arithmetic; the catalogue
pin fi(2^54+1,...) cannot pass because the double input is
already rounded before fi sees it, in MATLAB too).

Also pins the acotd interpreter fix: the MathWorks acotd page
gives range [-90,90] with acotd([0 20 Inf]) = [90 2.8624 0],
so acotd = atand(1/x) and acotd(-1) = -45, not 135.
"""
import unittest

import numpy as np

import mr

NEW = ("globalfimath resetglobalfimath removeglobalfimathpref "
       "savefipref unitquantize assignmentquantizer "
       "exponentlength exponentbias tostring noverflows "
       "nunderflows noperations maxlog minlog resetlog "
       "isnumerictype isscaleddouble isboolean").split()
OVERRIDDEN = (
    "fi sfi ufi fimath numerictype quantizer fipref quantize "
    "setfimath removefimath lowerbound upperbound bin hex oct "
    "dec sdec isfixed wordlength fractionlength double single "
    "logical eps range num2hex hex2num realmax realmin cast "
    "rescale abs class isa size numel length ndims "
    "isempty").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat497(unittest.TestCase):
    def tearDown(self):
        env("resetglobalfimath;"
            "fipref('DataTypeOverride','ForceOff',"
            "'NumberDisplay','RealWorldValue');")

    def test_d1_occupied_dispatch(self):
        e = env("a=fi(pi,1,8,3);x=double(a);e=eps(a);"
                "r=range(a);rd=r.Data;"
                "[lo,hi]=range(a);lod=lo.Data;hid=hi.Data;"
                "mx=realmax(a);mn=realmin(a);"
                "b=cast(2.7,'like',a);bd=b.Data;"
                "c=cast(a,'double');s=rescale(a,4);sd=s.Data;"
                "sf=s.FractionLength;"
                "q=quantizer('fixed',[4 2],'floor');"
                "qr=range(q);qe=eps(q);h=num2hex(q,-0.25);"
                "hx=hex2num(q,h);qmx=realmax(q);qmn=realmin(q);")
        got = [arr(e, k)[0, 0] for k in
               "x e lod hid mx mn bd c sd sf qe hx qmx qmn"
               .split()]
        self.assertEqual(got, [3.125, 0.125, -16.0, 15.875,
                               15.875, 0.125, 2.75, 3.125,
                               3.125, 4, 0.25, -0.25, 1.75,
                               0.25])
        np.testing.assert_allclose(arr(e, "rd"), [[-16, 15.875]])
        np.testing.assert_allclose(arr(e, "qr"), [[-2, 1.75]])
        self.assertEqual(e["h"], "F")
        # core meanings survive off fi/quantizer
        e = env("x=double(3);y=range([1 5 3]);h=num2hex(1);"
                "z=cast(300,'uint8');")
        self.assertEqual(arr(e, "x")[0, 0], 3.0)
        self.assertEqual(arr(e, "y")[0, 0], 4.0)
        self.assertEqual(e["h"], "3ff0000000000000")

    def test_d2_class_shape_and_assignment(self):
        e = env("a=fi([1 2;3 4],1,8,3);c1=class(a);"
                "c2=class(numerictype());c3=class(fimath());"
                "c4=class(quantizer());c5=class(fipref());"
                "i1=isa(a,'fi');i2=isa(a,'numeric');"
                "s=size(a);n=numel(a);b=a';bd=b.Data;"
                "a.WordLength=4;w=a.WordLength;d=a.Data;")
        self.assertEqual([e[k] for k in
                          ("c1", "c2", "c3", "c4", "c5")],
                         ["fi", "embedded.numerictype",
                          "embedded.fimath",
                          "embedded.quantizer",
                          "embedded.fipref"])
        self.assertTrue(bool(arr(e, "i1")[0, 0]))
        self.assertTrue(bool(arr(e, "i2")[0, 0]))
        np.testing.assert_allclose(arr(e, "s"), [[2, 2]])
        self.assertEqual(arr(e, "n")[0, 0], 4.0)
        np.testing.assert_allclose(
            arr(e, "bd"), [[1, 3], [2, 4]])
        # WordLength 8 -> 4 requantizes: 1,2,3,4 at f=3
        # saturate to the s4,3 range [-1, 0.875]
        self.assertEqual(arr(e, "w")[0, 0], 4.0)
        np.testing.assert_allclose(
            arr(e, "d"), [[0.875, 0.875], [0.875, 0.875]])

    def test_d3_arithmetic(self):
        # documented FullPrecision examples
        e = env("a=fi(0.234375,0,4,6);c=a+a;d=c.Data;"
                "w=c.WordLength;f=c.FractionLength;bn=bin(c);"
                "a2=fi(pi,1,16,13);b2=fi(0.1,1,12,14);"
                "c2=a2+b2;d2=c2.Data;w2=c2.WordLength;"
                "f2=c2.FractionLength;"
                "a3=fi(pi,1,20);b3=fi(exp(1),1,16);c3=a3*b3;"
                "w3=c3.WordLength;f3=c3.FractionLength;"
                "a4=fi(pi);b4=0.5*a4;w4=b4.WordLength;"
                "f4=b4.FractionLength;")
        got = [arr(e, k)[0, 0] for k in
               "d w f w2 f2 w3 f3 w4 f4".split()]
        self.assertEqual(got, [0.46875, 5, 6, 18, 14, 36, 30,
                               32, 28])
        self.assertEqual(e["bn"], "11110")
        self.assertAlmostEqual(arr(e, "d2")[0, 0], 3.2416,
                               places=3)
        # SpecifyPrecision, KeepLSB, KeepMSB, CastBeforeSum
        e = env("F=fimath('SumMode','SpecifyPrecision',"
                "'SumWordLength',8,'SumFractionLength',0);"
                "a=fi(8,1,8,0,F);b=fi(3,1,8,0);c=a+b;d=c.Data;"
                "w=c.WordLength;"
                "F2=fimath('SumMode','KeepLSB',"
                "'SumWordLength',8);"
                "a2=fi(1,1,8,3,F2);b2=fi(2,1,8,3);c2=a2+b2;"
                "d2=c2.Data;w2=c2.WordLength;f2=c2.FractionLength;"
                "F3=fimath('ProductMode','KeepMSB',"
                "'ProductWordLength',8);"
                "a3=fi(1.5,1,8,4,F3);b3=fi(2.5,1,8,4);"
                "c3=a3.*b3;d3=c3.Data;w3=c3.WordLength;"
                "f3=c3.FractionLength;"
                "F4=fimath('SumMode','SpecifyPrecision',"
                "'SumWordLength',4,'SumFractionLength',0,"
                "'CastBeforeSum',1);"
                "a4=fi(3.4,1,8,4,F4);b4=fi(3.4,1,8,4);"
                "c4=a4+b4;d4=c4.Data;"
                "F5=fimath('SumMode','SpecifyPrecision',"
                "'SumWordLength',4,'SumFractionLength',0,"
                "'CastBeforeSum',0);"
                "a5=fi(3.4,1,8,4,F5);b5=fi(3.4,1,8,4);"
                "c5=a5+b5;d5=c5.Data;")
        got = [arr(e, k)[0, 0] for k in
               "d w d2 w2 f2 d3 w3 f3 d4 d5".split()]
        self.assertEqual(got, [11, 8, 3, 8, 3, 4, 8, 0, 6, 7])
        # double operand, comparison, unary, abs
        e = env("a=fi(1,1,8,3);b=a+1;d=b.Data;w=b.WordLength;"
                "c=-a;cd=c.Data;e=abs(fi(-2,1,8,3));ed=e.Data;"
                "g=a>fi(2,1,8,3);h=a==fi(1,1,8,3);"
                "m=fi([1 2],1,8,3)*fi([3;4],1,8,3);md=m.Data;")
        got = [arr(e, k)[0, 0] for k in "d w cd ed md".split()]
        self.assertEqual(got, [2, 9, -1, 2, 11])
        self.assertFalse(bool(arr(e, "g")[0, 0]))
        self.assertTrue(bool(arr(e, "h")[0, 0]))
        with self.assertRaises(mr.EvalError):
            env("a=fi(1,1,8,3);b=a./a;")

    def test_d4_quantizer_state(self):
        e = env("q=quantizer([4 3]);mx0=q.Max;mn0=q.Min;"
                "y=quantize(q,[100 -100 0.01]);"
                "no=q.NOverflows;nu=q.NUnderflows;"
                "np=q.NOperations;mx=q.Max;mn=q.Min;"
                "no2=noverflows(q);mx2=maxlog(q);"
                "reset(q);mx3=q.Max;no3=q.NOverflows;")
        self.assertEqual(arr(e, "mx0")[0, 0],
                         -1.7976931348623157e308)
        self.assertEqual(arr(e, "mn0")[0, 0],
                         1.7976931348623157e308)
        got = [arr(e, k)[0, 0] for k in
               "no nu np mx mn no2 mx2 no3".split()]
        self.assertEqual(got, [2, 1, 3, 0.875, -1, 2, 0.875, 0])
        self.assertEqual(arr(e, "mx3")[0, 0],
                         -1.7976931348623157e308)

    def test_d5_float_numerictype(self):
        e = env("T=numerictype('double');m=T.DataTypeMode;"
                "a=fi(pi,T);d=a.Data;x=isfixed(a);c=class(a);"
                "T2=numerictype('single');a2=fi(pi,T2);"
                "d2=a2.Data;"
                "T3=numerictype('boolean');a3=fi(2,T3);"
                "d3=a3.Data;b3=isboolean(T3);"
                "T4=numerictype('DataTypeMode',"
                "'Scaled double: binary point scaling',"
                "'WordLength',8,'FractionLength',3);"
                "a4=fi(pi,T4);d4=a4.Data;s4=isscaleddouble(a4);"
                "w4=a4.WordLength;")
        self.assertEqual(e["m"], "Double")
        self.assertEqual(e["c"], "fi")
        self.assertAlmostEqual(arr(e, "d")[0, 0], np.pi)
        self.assertFalse(bool(arr(e, "x")[0, 0]))
        self.assertAlmostEqual(arr(e, "d2")[0, 0],
                               float(np.float32(np.pi)))
        self.assertEqual(arr(e, "d3")[0, 0], 1.0)
        self.assertTrue(bool(arr(e, "b3")[0, 0]))
        self.assertAlmostEqual(arr(e, "d4")[0, 0], np.pi)
        self.assertTrue(bool(arr(e, "s4")[0, 0]))
        self.assertEqual(arr(e, "w4")[0, 0], 8.0)

    def test_d6_value_and_data_properties(self):
        e = env("a=fi(0.1,1,16,15);v=a.Value;x=a.data;"
                "i=a.int;bn=bin(a);")
        self.assertEqual(e["v"], "0.100006103515625")
        self.assertAlmostEqual(arr(e, "x")[0, 0],
                               0.100006103515625)
        self.assertEqual(arr(e, "i")[0, 0], 3277.0)
        self.assertEqual(e["bn"], "0000110011001101")

    def test_d7_global_and_pref(self):
        e = env("F=fimath('RoundingMethod','Floor');"
                "globalfimath(F);a=fi(1.99,1,8,3);d=a.Data;"
                "r=a.RoundingMethod;l=isfimathlocal(a);"
                "F2=fimath();r2=F2.RoundingMethod;"
                "resetglobalfimath;b=fi(1.99,1,8,3);bd=b.Data;")
        # floor: 1.99 -> 1.875; nearest after reset -> 2
        self.assertEqual(arr(e, "d")[0, 0], 1.875)
        self.assertEqual(e["r"], "Floor")
        self.assertFalse(bool(arr(e, "l")[0, 0]))
        self.assertEqual(e["r2"], "Floor")
        self.assertEqual(arr(e, "bd")[0, 0], 2.0)
        e = env("p=fipref('DataTypeOverride','TrueDoubles');"
                "a=fi(pi,1,8,3);d=a.Data;m=a.DataTypeMode;"
                "p2=fipref();o=p2.DataTypeOverride;"
                "fipref('DataTypeOverride','ForceOff');"
                "b=fi(pi,1,8,3);bd=b.Data;")
        self.assertAlmostEqual(arr(e, "d")[0, 0], np.pi)
        self.assertEqual(e["m"], "Double")
        self.assertEqual(e["o"], "TrueDoubles")
        self.assertEqual(arr(e, "bd")[0, 0], 3.125)

    def test_d8_new_names_and_exact_wide(self):
        e = env("a=fi(2^54+4,0,60,0);b=bin(a);dc=dec(a);"
                "q=quantizer('float',[6 3]);r=range(q);"
                "el=exponentlength(q);eb=exponentbias(q);"
                "s=tostring(q);"
                "qa=assignmentquantizer(fi(pi,1,8,3));"
                "fmt=qa.Format;"
                "y=unitquantize(quantizer('fixed','nearest',"
                "'saturate',[4 3]),0.97);")
        self.assertEqual(len(e["b"]), 60)
        self.assertTrue(e["b"].endswith("100"))
        self.assertEqual(e["dc"], "18014398509481988")
        np.testing.assert_allclose(arr(e, "r"), [[-14, 14]])
        self.assertEqual(arr(e, "el")[0, 0], 3.0)
        self.assertEqual(arr(e, "eb")[0, 0], 3.0)
        self.assertEqual(e["s"],
                         "quantizer('float', 'floor', [6 3])")
        np.testing.assert_allclose(arr(e, "fmt"), [[8, 3]])
        self.assertEqual(arr(e, "y")[0, 0], 0.875)

    def test_acotd_documented(self):
        e = env("x=acotd([0 20 Inf]);y=acotd(-1);z=acotd(2);"
                "w=acotd(1+1i);wr=real(w);wi=imag(w);")
        np.testing.assert_allclose(
            arr(e, "x"), [[90, 2.862405226111748, 0]])
        self.assertEqual(arr(e, "y")[0, 0], -45.0)
        self.assertAlmostEqual(arr(e, "z")[0, 0],
                               26.56505117707799)
        self.assertAlmostEqual(arr(e, "wr")[0, 0], 31.7175,
                               places=3)
        self.assertAlmostEqual(arr(e, "wi")[0, 0], -23.0535,
                               places=3)

    def test_help_examples(self):
        for name in NEW + OVERRIDDEN:
            help_text = mr.BUILTIN_HELP.get(name, "")
            examples = [line.split("مثال:", 1)[1].strip()
                        for line in help_text.splitlines()
                        if "مثال:" in line]
            self.assertTrue(examples, name)
            env(examples[0])


if __name__ == "__main__":
    unittest.main()
