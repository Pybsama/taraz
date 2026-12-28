#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for quantile/prctile in the AOT subset
(step 359).

Neither name was in aot.py before this step
(median compiled since step 151, mink/maxk at
347, the mov 'Endpoints' forms at 351/355). Now
b = quantile(a, p[, dim|'all'][, flag]
[, 'Method', method]) / prctile kin, [b] = ...
and the scalar-source forms compile, and the
names in a scalar context compile only for a
1-by-1 result.

Semantics are the interpreter's _prctile_builtin
and _quantile1, probed before implementation: p
is a signed numeric literal or a matrix literal
of them, quantile p in [0, 1] with an integer
p > 1 giving the n-quantiles k/(n+1) at p shape
1-by-n, prctile p in [0, 100]; NaN is removed by
default, 'includenan' making any NaN in a slice
the canonical NaN, as an empty or all-NaN
omitted slice is, and a later exact nan flag
wins; each probability's ranks are
introselected from the counted slice
(sorted once for many probabilities) and
interpolates at its method
position (midpoint/exact clip(p*n-0.5), inclusive
p*(n-1), exclusive clip(p*(n+1)-1)), as
lo + frac*(hi-lo) for a finite difference and
the convex form otherwise, the knot itself at
frac 0 even beside Inf, so
quantile([-1e308 1e308], 0.5) is 0; a knot
landing in a zero block holding both +0 and -0
falls back at run time, np.sort leaving the
equal zeros in input-dependent order, as median
does. 'all' is the nprob-by-1 column, a nonempty
vector under the default dimension takes p's
own shape with probabilities in column-major
order, and every other case replaces the
operating extent with nprob, empty shapes and
the 0-by-0 collapse to nprob-by-1 included; []
is the no-dimension form before any dimension,
[1]/[2] a dimension, 'all' overwrites a numeric
dimension and a numeric dimension after any
dimension is the interpreter's error. In place
computes aside in scratch first. A non-literal,
empty, out-of-range or over-large p, dim >= 3,
vecdim, a doubled dimension, an unknown or
case/space-variant option, a matrix-literal,
nested, string or expression source, and
complex or logical input stay with the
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
class TestAotQuantile359(unittest.TestCase):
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
        # Vector, matrix default/dim, p vector and
        # p matrix (column-major probability order),
        # 'all', integer-n quantiles.
        self.check("a=[1 2 3 4]; b=quantile(a,0.25);"
                   " r=b(1);", 1.5)
        self.check("a=[1 2;3 4;5 6];"
                   " b=quantile(a,[0.25 0.75]);"
                   " r=b(1,1)+b(2,2)*10"
                   "+size(b,1)*100+size(b,2)*1000;",
                   2256.5)
        self.check("a=[1 2;3 4;5 6];"
                   " b=quantile(a,[0.25 0.75],2);"
                   " r=b(3,1)*10+b(3,2);", 56.0)
        self.check("a=[1 2 3 4];"
                   " b=quantile(a,[0.25 0.5;0.75 1]);"
                   " r=b(2,1)*10+b(1,2);", 37.5)
        self.check("a=[1;2;3;4];"
                   " b=quantile(a,[0.25;0.75]);"
                   " r=size(b,1)*10+size(b,2)"
                   "+b(2);", 24.5)
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,[0.25 0.75],'all');"
                   " r=b(1)*10+b(2)"
                   "+size(b,1)*100+size(b,2)*1000;",
                   1218.5)
        self.check("a=[1 2 3]; b=quantile(a,3);"
                   " r=b(1)+b(2)*10+b(3)*100;",
                   296.25)
        self.check("a=[1 2;3 4;5 6];"
                   " b=quantile(a,3,2);"
                   " r=size(b,1)*10+size(b,2)"
                   "+b(3,3);", 39.0)
        self.check("a=[1 2 3 4]; b=prctile(a,25);"
                   " r=b(1);", 1.5)
        self.check("a=[1 2 3 4];"
                   " b=prctile(a,[25 75],1);"
                   " r=size(b,1)*10+size(b,2)"
                   "+b(1,2);", 26.0)
        # Methods, later pair winning; exact
        # 'Method' in any tail position.
        self.check("a=[1 2 3 4];"
                   " r=quantile(a,0.25,'Method',"
                   "'inclusive')+0;", 1.75)
        self.check("a=[1 2 3 4];"
                   " r=quantile(a,0.25,'Method',"
                   "'exclusive')+0;", 1.25)
        self.check("a=[1 2 3 4];"
                   " r=quantile(a,0.25,'Method',"
                   "'exact')+0;", 1.5)
        self.check("a=[1 2 3 4];"
                   " r=quantile(a,0.25,'Method',"
                   "'inclusive','Method',"
                   "'exclusive')+0;", 1.25)
        self.check("a=[1 2 3 4];"
                   " b=quantile(a,0.25,1,'Method',"
                   "'inclusive'); r=b(4);", 4.0)
        # NaN removed by default; includenan
        # poisons with the canonical NaN; a later
        # flag wins either way.
        self.check("a=[1 0/0 3]; b=quantile(a,0.5);"
                   " r=b(1);", 2.0)
        self.check("a=[1 0/0 3];"
                   " r=(quantile(a,0.5,'includenan')"
                   "~=quantile(a,0.5,'includenan'))"
                   "+0;", 1.0)
        self.check("a=[1 0/0 3];"
                   " b=quantile(a,0.5,'includenan',"
                   "'omitnan'); r=b(1);", 2.0)
        self.check("a=[0/0 0/0]; b=quantile(a,0.5);"
                   " r=(b(1)~=b(1));", 1.0)
        # Extremes: convex form, knot beside Inf,
        # Inf ends.
        self.check("a=[-1e308 1e308];"
                   " r=quantile(a,0.5)+0;", 0.0)
        self.check("a=[1 1/0]; r=quantile(a,0.5)+0;",
                   float("inf"))
        self.check("a=[1 1/0]; r=quantile(a,0)+0;",
                   1.0)
        self.check("a=[-1/0 1/0];"
                   " r=(quantile(a,0.5)"
                   "~=quantile(a,0.5))+0;", 1.0)
        # [] no-dimension, [2] dimension, 'all'
        # overwriting a numeric dimension.
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,0.5,[]); r=b(2);",
                   3.0)
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,0.5,[2]);"
                   " r=b(2)*10+size(b,1);", 37.0)
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,0.5,1,'all');"
                   " r=b(1);", 2.5)
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,0.5,'all','all');"
                   " r=b(1);", 2.5)
        # A large duplicate-heavy slice (the
        # introselect path) and nineteen
        # probabilities (the sort-once path),
        # against the interpreter bit for bit.
        self.check("a=zeros(1,500); s=12345;"
                   " for i=1:numel(a)"
                   " s=mod(s*48271,2147483647);"
                   " a(i)=mod(s,50)/7; end"
                   " b=quantile(a,[0.1 0.31 0.5 0.73"
                   " 0.9]);"
                   " r=b(1)+b(2)*10+b(3)*100"
                   "+b(4)*1000+b(5)*10000;")
        self.check("a=zeros(1,500); s=999;"
                   " for i=1:numel(a)"
                   " s=mod(s*48271,2147483647);"
                   " a(i)=mod(s,50)/7; end"
                   " b=quantile(a,19);"
                   " r=b(1)+b(10)*10+b(19)*100"
                   "+size(b,2);")

    def test_empty_and_scalar_source(self):
        # Empty shapes: the operating extent is
        # replaced by nprob, the 0-by-0 default
        # collapsing to nprob-by-1.
        self.check("a=zeros(0,0);"
                   " b=quantile(a,[0.25 0.75]);"
                   " r=size(b,1)*10+size(b,2)"
                   "+(b(1)~=b(1));", 22.0)
        self.check("a=zeros(0,3); b=quantile(a,0.5);"
                   " r=size(b,1)*10+size(b,2);", 13.0)
        self.check("a=zeros(3,0);"
                   " b=quantile(a,[0.25 0.75]);"
                   " r=size(b,1)*10+size(b,2);", 20.0)
        self.check("a=zeros(1,0);"
                   " b=quantile(a,[0.25 0.75]);"
                   " r=size(b,1)*10+size(b,2);", 12.0)
        self.check("a=zeros(0,1);"
                   " b=quantile(a,[0.25 0.75]);"
                   " r=size(b,1)*10+size(b,2);", 21.0)
        self.check("a=zeros(0,3);"
                   " b=quantile(a,0.5,2);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=zeros(3,0);"
                   " b=quantile(a,0.5,2);"
                   " r=size(b,1)*10+size(b,2)"
                   "+(b(1)~=b(1));", 32.0)
        # Scalar source is the 1-by-1 case, p shape
        # and dim forms included; -0 and Inf keep
        # their bits, NaN is canonical.
        self.check("x=5; b=quantile(x,[0.25 0.75]);"
                   " r=b(1)*10+b(2);", 55.0)
        self.check("x=5; b=quantile(x,[0.25 0.75],1);"
                   " r=size(b,1)*10+size(b,2);", 21.0)
        self.check("x=-0; r=1/quantile(x,0.5);",
                   float("-inf"))
        self.check("x=1/0; b=prctile(x,50); r=b(1);",
                   float("inf"))
        self.check("x=0/0; b=quantile(x,0.5);"
                   " r=(b(1)~=b(1));", 1.0)
        self.check("a=[-0]; b=quantile(a,0.5);"
                   " r=1/b(1);", float("-inf"))

    def test_scalar_context_and_in_place(self):
        # The scalar context compiles for a 1-by-1
        # result; a wider result falls back. The
        # assignment target is scalar-readable, so
        # r = b + 0 compiles with the runtime
        # shape check, and size(b) keeps the array.
        self.check("a=[1 2 3]; r=quantile(a,0.5)+0;",
                   2.0)
        self.check("a=[1 2;3 4];"
                   " r=quantile(a,0.5)+0;",
                   2.0, path="interpreter")
        self.check("a=[1 2 3]; b=quantile(a,0.5);"
                   " r=b+0;", 2.0)
        self.check("a=[1 2;3 4]; b=quantile(a,0.5);"
                   " r=b(1)+0;", 2.0)
        self.check("a=[1 2;3 4]; b=quantile(a,0.5);"
                   " r=size(b,1)*10+size(b,2);", 12.0)
        self.check("a=[1 2;3 4];"
                   " r=quantile(a,0.5,'all')+0;", 2.5)
        self.check("a=[1 2 3 4];"
                   " r=quantile(a,0.25)"
                   "+quantile(a,0.75)*10;", 36.5)
        self.check("x=5; r=quantile(x,0.5)+0;", 5.0)
        # In place through the scratch, shape
        # following the percentile axis; [b] and
        # [~] single-target forms.
        self.check("a=[1 2;3 4]; a=quantile(a,0.5);"
                   " r=size(a,1)*10+size(a,2)"
                   "+a(1)+a(2)*10;", 44.0)
        self.check("a=[1 2 3 4];"
                   " a=quantile(a,[0.25 0.75]);"
                   " a=quantile(a,0.5); r=a(1);",
                   2.5)
        self.check("a=[1 2 3]; [b]=quantile(a,0.5);"
                   " r=b(1);", 2.0)
        self.check("a=[1 2 3]; [~]=quantile(a,0.5);"
                   " r=7;", 7.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles sixteen
        # spellings (scalar/vector/matrix p,
        # prctile, dim 1/2/[], 'all', integer-n,
        # the three methods with a later pair
        # winning, includenan and flag order,
        # in-place), source shapes cycle through
        # 0..4 rows and 0..4 columns, and the
        # values are v*2^e with v in -3..3 and e
        # in -2..2, with -0, NaN, +/-Inf,
        # +/-1e308 and 5e-324 injected (-0 except
        # in the six spellings whose knot can land
        # in a mixed-sign zero block and fall back
        # by design; that path is covered in the
        # fallback test). The output is folded
        # into two modular hashes by the exact
        # code of step 347, so a one-position or
        # one-bit difference anywhere changes the
        # hash.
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
            " if t==4, if d~=4, if d~=6, if d~=7,"
            " if d~=8, if d~=9, if d~=14, %s=-0;"
            " end, end, end, end, end, end"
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
            " d=mod(cc,16);"
            " a=zeros(mod(cc,5),mod(cc*3,5));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0,"
            " out=quantile(a,0.31);"
            " elseif d==1,"
            " out=quantile(a,[0.31 0.73]);"
            " elseif d==2,"
            " out=prctile(a,[31 73],1);"
            " elseif d==3,"
            " out=quantile(a,0.73,2,'includenan');"
            " elseif d==4,"
            " out=quantile(a,3,'Method','inclusive');"
            " elseif d==5,"
            " out=quantile(a,[0.31;0.73],'all');"
            " elseif d==6,"
            " out=prctile(a,73,2,'Method',"
            "'exclusive');"
            " elseif d==7,"
            " out=quantile(a,0.5);"
            " elseif d==8,"
            " out=quantile(a,[0.25 0.5;0.75 1]);"
            " elseif d==9,"
            " out=prctile(a,25,1,'includenan',"
            "'Method','inclusive');"
            " elseif d==10,"
            " out=quantile(a,2,2);"
            " elseif d==11,"
            " out=quantile(a,0.31,1,'omitnan',"
            "'includenan');"
            " elseif d==12,"
            " a=quantile(a,[0.31 0.73]); out=a;"
            " elseif d==13,"
            " out=quantile(a,0.73,'Method',"
            "'exclusive','Method','inclusive');"
            " elseif d==14,"
            " out=prctile(a,[0 100]);"
            " else"
            " out=quantile(a,0.31,[]);"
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
        # A non-literal p, dim 3, vecdim, a
        # case/space-variant option, a
        # matrix-literal source.
        self.check("a=[1 2 3]; p=0.5;"
                   " b=quantile(a,p); r=b(1);",
                   2.0, path="interpreter")
        self.check("a=[1 2 3]; b=quantile(a,0.5,3);"
                   " r=b(3);", 3.0, path="interpreter")
        self.check("a=[1 2;3 4];"
                   " b=quantile(a,0.5,[1 2]); r=b(1);",
                   2.5, path="interpreter")
        self.check("a=[1 2 3 4];"
                   " b=quantile(a,0.25,' method ',"
                   "' INCLUSIVE '); r=b(1);",
                   1.75, path="interpreter")
        self.check("b=quantile([1 2 3],0.5); r=b(1);",
                   2.0, path="interpreter")
        # A knot in a mixed-sign zero block falls
        # back at run time, either input order.
        self.check("a=[-0 0 1]; b=quantile(a,0.5);"
                   " r=1/b(1);", float("inf"),
                   path="interpreter")
        self.check("a=[0 -0 1]; b=quantile(a,0.5);"
                   " r=1/b(1);", float("-inf"),
                   path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2 3]; r=quantile(a,1.5);",
                    "a=[1 2 3]; r=prctile(a,101);",
                    "a=[1 2 3]; r=quantile(a,[]);",
                    "a=[1 2 3];"
                    " r=quantile(a,0.5,1,1);",
                    "a=[1 2 3];"
                    " r=quantile(a,0.5,'all',1);",
                    "a=[1 2 3];"
                    " r=quantile(a,0.5,1,[]);",
                    "a=[1 2 3];"
                    " r=quantile(a,0.5,'bogus');",
                    "a=[1 2 3];"
                    " r=quantile(a,0.5,'Method');",
                    "a=[1 2 3];"
                    " [b,c]=quantile(a,0.5); r=b;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 359 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,500); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " t=0; for k=1:1000,"
               " b=quantile(a,[0.1 0.25 0.5 0.75"
               " 0.9]);"
               " t=t+b(1)+b(5);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-quantile359-") as td:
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
        print(f"quantile hot loop: "
              f"interpreter {interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
