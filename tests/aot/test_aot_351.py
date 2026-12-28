#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for movmean/movsum 'Endpoints' in the AOT
subset (step 351).

movmean/movsum compiled since step 191 with shrink
endpoints only; every 'Endpoints' form stayed with
the interpreter. Now an exact 'Endpoints' pair --
'shrink', 'discard', 'fill' or a real numeric fill
literal (unary sign included) -- compiles for
movmean/movsum only, in any position after the
window beside dim and the nan flag, a later pair
overwriting an earlier one. The other mov kin
(movstd/movvar/movmin/movmax/movmedian/movmad/
movprod) keep 'Endpoints' with the interpreter,
unchanged.

Semantics are the interpreter's _mov_builtin,
probed before implementation: 'discard' keeps only
wholly-inside windows and shortens the operating
dimension to max(extent-kb-kf, 0), empty shapes
included (zeros(0,5) by default stays 0-by-5,
dimension 1 being first non-singleton; along
dimension 2 it becomes 0-by-3 for k = 3); 'fill'
pads with NaN, poisoning the window with the
canonical NaN unless 'omitnan' drops the padding;
a numeric fill is counted in the window sum and in
movmean's divisor, entering the pairwise
long-double grouping at its padding positions, so
an Inf fill against a -Inf element is the hardware
negative NaN and a -0 fill over a -0 window sums
to +0. A scalar source is the 1-by-1 case, except
'discard' wider than the one element, which is
the 0-by-1 (dim 1 or default) or 1-by-0 (dim 2)
empty. In a scalar context only a 1-by-1 result
compiles ('discard' can shorten a longer single
slice to one). In place goes through the aside
copy, the recorded shape updated after a
'discard'. A missing, unknown, case/space-variant,
non-literal, matrix or complex 'Endpoints' value,
'SamplePoints', and mixed nan flags stay with the
interpreter.
"""
import math
import shutil
import statistics
import struct
import subprocess
import tempfile
import time
import unittest

from aot import compile_binary, run_aot
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotMovEndpoints351(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value),
                             bits(expected), src)

    def test_assignment_forms(self):
        # discard: wholly-inside windows only.
        self.check("a=[1 2 3 4];"
                   " b=movmean(a,3,'Endpoints','discard');"
                   " r=size(b,1)*100+size(b,2)*10"
                   "+b(1)*2+b(2);", 127.0)
        self.check("a=[1;2;3;4];"
                   " b=movsum(a,3,'Endpoints','discard');"
                   " r=size(b,1)*100+b(1)*10+b(2);",
                   269.0)
        # Even window and [kb kf] discard.
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,2,'Endpoints','discard');"
                   " r=size(b,2)*100+b(1)*10+b(3);",
                   337.0)
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,[2 0],'Endpoints',"
                   "'discard');"
                   " r=size(b,2)*100+b(1)*10+b(2);",
                   269.0)
        # discard wider than the extent: empty.
        self.check("a=[1 2];"
                   " b=movmean(a,5,'Endpoints','discard');"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        # fill: NaN padding poisons, omitnan drops it.
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,3,'Endpoints','fill');"
                   " r=(b(1)~=b(1))*100+b(2)*10"
                   "+(b(4)~=b(4));", 161.0)
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,3,'Endpoints','fill',"
                   "'omitnan');"
                   " r=b(1)*100+b(4);", 307.0)
        self.check("a=[1 2 3 4];"
                   " b=movmean(a,3,'omitnan','Endpoints',"
                   "'fill');"
                   " r=b(1)*10+b(4);", 18.5)
        # Numeric fill counted in sum and divisor.
        self.check("a=[1 2 3 4];"
                   " b=movmean(a,3,'Endpoints',10);"
                   " r=b(1)*3+b(4)*3;", 30.0)
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,2,'Endpoints',100);"
                   " r=b(1)*10+b(4);", 1017.0)
        self.check("a=[1 2 3 4];"
                   " b=movsum(a,3,'Endpoints',-5);"
                   " r=b(1)*10+b(4);", -18.0)
        # Numeric fill beside a NaN element.
        self.check("a=[1 0/0 3];"
                   " b=movmean(a,3,'Endpoints',10,"
                   "'omitnan');"
                   " r=b(1)*10+b(2)*10+b(3);", 81.5)
        self.check("a=[1 0/0 3];"
                   " b=movmean(a,3,'Endpoints',10);"
                   " r=(b(2)~=b(2))*10+(b(1)~=b(1));",
                   11.0)
        # -0 fill over a -0 window sums to +0.
        self.check("a=[-0 -0];"
                   " b=movsum(a,3,'Endpoints',-0);"
                   " r=1/b(1);", float("inf"))
        # Inf fill against -Inf: the hardware NaN,
        # its sign read through 1/b (positive here,
        # as the interpreter's long-double sum has
        # it).
        self.check("a=[-1/0 2];"
                   " b=movsum(a,[1 0],'Endpoints',1e999);"
                   " r=(b(1)~=b(1))*10+(1/b(1)<0);",
                   10.0)
        # Explicit shrink is the default.
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'Endpoints','shrink');"
                   " r=b(1)*10+b(3);", 17.5)
        # A later pair overwrites an earlier one;
        # dim and flag in any order.
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'Endpoints','discard',"
                   "'Endpoints','shrink');"
                   " r=size(b,2)*10+b(2);", 32.0)
        self.check("a=[1 2;3 4;5 6];"
                   " b=movsum(a,3,'Endpoints','discard',2);"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=[1 2;3 4;5 6];"
                   " b=movsum(a,3,1,'Endpoints',0);"
                   " r=b(1,1)*10+b(3,2);", 50.0)
        # [0 0] discard is the identity window.
        self.check("a=[1 0/0 3];"
                   " b=movsum(a,[0 0],'Endpoints',"
                   "'discard','omitnan');"
                   " r=b(1)*10+b(2)+b(3);", 13.0)

    def test_empty_and_scalar_source(self):
        # Empty shapes: discard shortens the operating
        # dimension even then; the default dimension
        # of zeros(0,5) is 1, so it stays 0-by-5.
        self.check("a=zeros(0,5);"
                   " b=movmean(a,3,'Endpoints','discard');"
                   " r=size(b,1)*10+size(b,2);", 5.0)
        self.check("a=zeros(0,5);"
                   " b=movmean(a,3,2,'Endpoints',"
                   "'discard');"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(5,0);"
                   " b=movmean(a,3,1,'Endpoints',"
                   "'discard');"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(1,0);"
                   " b=movsum(a,3,'Endpoints','fill');"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("a=zeros(0,0);"
                   " b=movsum(a,3,'Endpoints',7);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        # Scalar source.
        self.check("x=5; b=movsum(x,3,'Endpoints',10);"
                   " r=b(1);", 25.0)
        self.check("x=5;"
                   " b=movmean(x,3,'Endpoints','fill');"
                   " r=(b(1)~=b(1));", 1.0)
        self.check("x=5;"
                   " b=movmean(x,3,'Endpoints','fill',"
                   "'omitnan'); r=b(1);", 5.0)
        self.check("x=0/0;"
                   " b=movsum(x,3,'Endpoints',10,"
                   "'omitnan'); r=b(1);", 20.0)
        # Scalar discard wider than one element:
        # 0-by-1 by default / dim 1, 1-by-0 dim 2.
        self.check("x=5;"
                   " b=movmean(x,3,'Endpoints','discard');"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("x=5;"
                   " b=movmean(x,3,2,'Endpoints',"
                   "'discard');"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("x=5;"
                   " b=movmean(x,[0 0],'Endpoints',"
                   "'discard'); r=b(1);", 5.0)

    def test_scalar_context_and_in_place(self):
        # discard shortening a single slice to 1-by-1
        # compiles in a scalar context; wider or
        # emptier results fall back.
        self.check("a=[1 2 3];"
                   " r=movmean(a,3,'Endpoints','discard')"
                   "+0;", 2.0)
        self.check("a=[1;2;3];"
                   " r=movsum(a,3,'Endpoints','discard')"
                   "+0;", 6.0)
        self.check("a=[1 2 3 4];"
                   " r=movmean(a,3,'Endpoints','discard')"
                   "+0;", 2.0, path="interpreter")
        self.check("x=5; r=movsum(x,3,'Endpoints',10)"
                   "+0;", 25.0)
        self.check("a=[5];"
                   " r=movmean(a,3,'Endpoints',10)+0;",
                   25.0 / 3.0)
        # In place, discard included: the recorded
        # shape follows the shrunken result and a
        # second pass reads the new extent.
        self.check("a=[1 2 3 4];"
                   " a=movmean(a,3,'Endpoints','discard');"
                   " r=size(a,2)*10+a(1)*2+a(2);", 27.0)
        self.check("a=[1;2;3;4];"
                   " a=movsum(a,3,'Endpoints','discard');"
                   " a=movsum(a,3,'Endpoints','discard');"
                   " r=size(a,1)*10+size(a,2);", 1.0)
        self.check("a=[1 2 3];"
                   " a=movsum(a,3,'Endpoints',100);"
                   " r=a(1)+a(3);", 208.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # the form cycles ten spellings (movmean/
        # movsum, discard default/dim 1/dim 2, fill,
        # fill omitnan, numeric fill, numeric fill
        # omitnan, explicit shrink, in-place discard,
        # [kb kf] numeric fill), source shapes cycle
        # through 0..4 rows and 0..4 columns, and the
        # values are v*2^e with v in -3..3 and e in
        # -2..2, with -0, NaN, +/-Inf, +/-1e308 and
        # 5e-324 injected. The output is folded into
        # two modular hashes by the exact code of
        # step 347, so a one-position or one-bit
        # difference anywhere changes the hash.
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
                " if x~=x, code=4000001;"
                " sg=(1/x<0); ex=0;"
                " elseif x==1/0, code=4000002; sg=0; ex=0;"
                " elseif x==-1/0, code=4000003; sg=0; ex=0;"
                " elseif x==0, code=4000004;"
                " sg=(1/x<0); ex=0;"
                " else sg=(x<0);"
                " ex=floor(log(abs(x))/log(2));"
                " mant=abs(x)/2^ex;"
                " while mant>=2, mant=mant/2; ex=ex+1; end"
                " while mant<1, mant=mant*2; ex=ex-1; end"
                " code=round(mant*4503599627370496); end"
                " h1=mod(h1*1000003+mod(code,2147483647)"
                "+sg*7+ex+2000,2147483647);"
                " h2=mod(h2*999983+mod(code,1000000007)"
                "+sg*13+ex+2000,1000000007);"
                " end")
        value = (
            " s=mod(s*48271,2147483647);"
            " v=mod(s,7)-3; t=mod(s,89);"
            " e=mod(s,5)-2;"
            " %s=v*2^e;"
            " if t==4, %s=-0;"
            " elseif t==5, %s=0/0;"
            " elseif t==6, %s=1/0;"
            " elseif t==7, %s=-1/0;"
            " elseif t==8, %s=1e308;"
            " elseif t==9, %s=-1e308;"
            " elseif t==10, %s=5e-324; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " v=0; t=0; e=0; d=0;"
            " a=zeros(1,1); out=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,10);"
            " a=zeros(mod(cc,5),mod(cc*3,5));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0,"
            " out=movmean(a,3,'Endpoints','discard');"
            " elseif d==1,"
            " out=movsum(a,4,1,'Endpoints','discard');"
            " elseif d==2,"
            " out=movmean(a,2,2,'Endpoints','discard');"
            " elseif d==3,"
            " out=movsum(a,3,'Endpoints','fill');"
            " elseif d==4,"
            " out=movmean(a,5,'Endpoints','fill',"
            "'omitnan');"
            " elseif d==5,"
            " out=movmean(a,3,'Endpoints',10);"
            " elseif d==6,"
            " out=movsum(a,4,'Endpoints',-0.5,"
            "'omitnan');"
            " elseif d==7,"
            " out=movmean(a,3,'Endpoints','shrink');"
            " elseif d==8,"
            " a=movsum(a,3,'Endpoints','discard');"
            " out=a;"
            " else out=movmean(a,[2 1],'Endpoints',"
            "-7);"
            " end"
            " el=el+numel(out);"
            + fold("out") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"]
                       .ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))

    def test_fallbacks_stay_with_interpreter(self):
        # The other mov kin joined 'Endpoints' in step
        # 355; these now compile, same values.
        self.check("a=[1 2 3];"
                   " b=movstd(a,3,'Endpoints','discard');"
                   " r=b(1);", 1.0, path="compiled")
        self.check("a=[1 2 3];"
                   " b=movmin(a,3,'Endpoints','fill');"
                   " r=b(2);", 1.0, path="compiled")
        self.check("a=[1 2 3];"
                   " b=movprod(a,3,'Endpoints',0);"
                   " r=b(2);", 6.0, path="compiled")
        # Case/space variants normalise in the
        # interpreter.
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,' endpoints ',"
                   "' DISCARD '); r=b(1);",
                   2.0, path="interpreter")
        # A non-literal or matrix fill, SamplePoints.
        self.check("a=[1 2 3]; f=10;"
                   " b=movmean(a,3,'Endpoints',f);"
                   " r=b(1);", 13.0 / 3.0,
                   path="interpreter")
        self.check("a=[1 2 3];"
                   " b=movmean(a,3,'SamplePoints',"
                   "[1 2 3]); r=b(2);",
                   2.0, path="interpreter")
        # Scalar-context 'discard' emptying the one
        # element falls back; the empty result stands.
        self.check("x=5;"
                   " y=movmean(x,3,'Endpoints','discard')"
                   "+0; r=size(y,1)*10+size(y,2);",
                   1.0, path="interpreter")
        # A matrix-literal source.
        self.check("b=movmean([1 2 3],3,'Endpoints',"
                   "'discard'); r=b(1);",
                   2.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2 3];"
                    " b=movmean(a,3,'Endpoints'); r=1;",
                    "a=[1 2 3];"
                    " b=movmean(a,3,'Endpoints','bogus');"
                    " r=1;",
                    "a=[1 2 3];"
                    " b=movmean(a,3,'Endpoints',[1 2]);"
                    " r=1;",
                    "a=[1 2 3];"
                    " b=movmean(a,3,'omitnan',"
                    "'includenan','Endpoints','fill');"
                    " r=1;",
                    "a=[1 2 3];"
                    " b=movmean(a,3,1,2,'Endpoints',"
                    "'fill'); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 351 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,500); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " t=0; for k=1:1000,"
               " b=movmean(a,5,'Endpoints',0);"
               " t=t+b(1)+b(500);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-movep351-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertEqual(
                bits(float(out.stdout.strip())),
                bits(interp_value))
            run_source(src)
            subprocess.run([bin_path], capture_output=True)
            interp_times, binary_times = [], []
            for _ in range(5):
                start = time.perf_counter()
                run_source(src)
                interp_times.append(
                    (time.perf_counter() - start) * 1000.0)
                start = time.perf_counter()
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"movmean Endpoints hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
