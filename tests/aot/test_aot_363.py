#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for bounds in the AOT subset (step 363).

bounds was not in aot.py before this step
(cummax/cummin, diff, mode, gradient and
trapz/cumtrapz already compiled; nnz is still
out). Now [lo, hi] = bounds(a[, dim | vecdim |
'all'][, flag]), the one-output lo = bounds(...)
and the scalar-source forms compile, and the
name in a scalar context compiles only for a
1-by-1 result.

Semantics are the interpreter's _bounds_builtin,
probed before implementation: the default
dimension is the first extent over 1 (else dim
1); a literal dim, vecdim or 'all' overwrites an
earlier dimension and a later exact
'omitnan'/'includenan' flag an earlier one;
dimensions past 2 drop out, so a lone dim >= 3
or [] is the identity with NaN canonicalised;
NaN is omitted by default, 'includenan' making
any NaN in a slice the canonical NaN in both
outputs, as an empty or all-NaN omitted slice
is; lo and hi are each the first extremum in
slice order (row-major for 'all'/vecdim, the
interpreter's ravel), a signed-zero tie keeping
that first element in both, every element a bit
copy; an empty source under 'all' or a vecdim
keeping two dimensions in range ([1 2], even
[1 1]) collapses to 0-by-0 in both outputs,
other empty shapes reducing as the dimension
says. In place and repeated targets compute
aside in scratch first; '~' discards either
output. A non-literal, zero, negative or
fractional dimension, an unknown or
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
class TestAotBounds363(unittest.TestCase):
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
        # Default (first extent over 1), dim 1/2,
        # 'all', vecdim either order and in a
        # matrix literal, one output, [lo] form.
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a);"
                   " r=lo(2)+hi(3)*10"
                   "+size(lo,1)*100+size(lo,2)*1000;",
                   3141.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a,2);"
                   " r=lo(2)+hi(1)*10"
                   "+size(lo,1)*100+size(lo,2)*1000;",
                   1240.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a,'all');"
                   " r=lo+hi*10;", 50.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a,[2 1]);"
                   " r=lo+hi*10;", 50.0)
        self.check("a=[3 1;4 2];"
                   " [lo,hi]=bounds(a,[1 2;2 1]);"
                   " r=lo+hi*10;", 41.0)
        self.check("a=[3 1 4;0 5 2]; lo=bounds(a);"
                   " r=lo(2);", 1.0)
        self.check("a=[3 1 4]; [lo]=bounds(a);"
                   " r=lo;", 1.0)
        # A later dimension overwrites an earlier
        # one, 'all' included, either way.
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a,1,2);"
                   " r=lo(2)+hi(1)*10;", 40.0)
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,1,'all');"
                   " r=lo+hi*10;", 41.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a,'all',1);"
                   " r=lo(2)+hi(3)*10;", 41.0)
        # Identity forms: [], a lone dim >= 3
        # (huge included), a vecdim all past 2.
        self.check("a=[3 0/0 4];"
                   " [lo,hi]=bounds(a,[]);"
                   " r=lo(1)+hi(3)*10"
                   "+(lo(2)~=lo(2))*100;", 143.0)
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,3);"
                   " r=lo(2)+hi(2)*10;", 11.0)
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,10000000000);"
                   " r=lo(2)+hi(2)*10;", 11.0)
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,[3 4]);"
                   " r=lo(2);", 1.0)
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,[1 3]);"
                   " r=lo(2)+size(lo,2)*10;", 31.0)
        # NaN omitted by default; includenan
        # poisons both outputs with the canonical
        # NaN; a later flag wins either way.
        self.check("a=[1 0/0 3];"
                   " [lo,hi]=bounds(a);"
                   " r=lo+hi*10;", 31.0)
        self.check("a=[1 0/0 3];"
                   " [lo,hi]=bounds(a,'includenan');"
                   " r=(lo~=lo)+(hi~=hi)*10;", 11.0)
        self.check("a=[1 0/0 3];"
                   " [lo,hi]=bounds(a,'includenan',"
                   "'omitnan'); r=lo+hi*10;", 31.0)
        self.check("a=[1 0/0 3];"
                   " [lo,hi]=bounds(a,'omitnan',"
                   "'includenan');"
                   " r=(lo~=lo)+(hi~=hi)*10;", 11.0)
        self.check("a=[3 0/0 4;0 5 2];"
                   " [lo,hi]=bounds(a,1,'includenan');"
                   " r=lo(1)+(lo(2)~=lo(2))*10"
                   "+hi(3)*100;", 410.0)
        self.check("a=[0/0 0/0];"
                   " [lo,hi]=bounds(a);"
                   " r=(lo~=lo)+(hi~=hi)*10;", 11.0)
        # Extremes and the signed-zero tie: the
        # first element in slice order stands in
        # both outputs, row-major for 'all'.
        self.check("a=[1/0 -1/0 2];"
                   " [lo,hi]=bounds(a);"
                   " r=lo+hi;", 0.0)
        self.check("a=[-0 0]; [lo,hi]=bounds(a);"
                   " r=1/lo+1/hi;", float("-inf"))
        self.check("a=[0 -0]; [lo,hi]=bounds(a);"
                   " r=1/lo+1/hi;", float("inf"))
        self.check("a=[-0 0;0 -0];"
                   " [lo,hi]=bounds(a,'all');"
                   " r=1/lo+1/hi;", float("-inf"))
        self.check("a=[0 -0;-0 0];"
                   " [lo,hi]=bounds(a,'all');"
                   " r=1/lo+1/hi;", float("inf"))
        self.check("a=[-0 0;0 -0];"
                   " [lo,hi]=bounds(a,1);"
                   " r=1/lo(1)+1/lo(2);", 0.0)

    def test_empty_and_scalar_source(self):
        # Empty shapes reduce as the dimension
        # says; 'all' and a vecdim keeping two
        # dimensions in range collapse to 0-by-0.
        self.check("a=zeros(0,0);"
                   " [lo,hi]=bounds(a);"
                   " r=size(lo,1)*10+size(lo,2);",
                   10.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a);"
                   " r=size(lo,1)*10+size(lo,2);",
                   1.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a,1);"
                   " r=size(lo,1)*10+size(lo,2)"
                   "+(lo(2)~=lo(2))*100;", 113.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a,2);"
                   " r=size(lo,1)*10+size(lo,2);",
                   1.0)
        self.check("a=zeros(3,0);"
                   " [lo,hi]=bounds(a,2);"
                   " r=size(lo,1)*10+size(lo,2)"
                   "+(hi(3)~=hi(3))*100;", 131.0)
        self.check("a=zeros(0,1);"
                   " [lo,hi]=bounds(a);"
                   " r=size(lo,1)*10+size(lo,2)"
                   "+(lo~=lo)*100;", 111.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a,'all');"
                   " r=size(lo,1)*10+size(lo,2)"
                   "+size(hi,1)*100+size(hi,2)*1000;",
                   0.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a,[1 1]);"
                   " r=size(lo,1)*10+size(lo,2);",
                   0.0)
        self.check("a=zeros(3,0);"
                   " [lo,hi]=bounds(a,[2 2]);"
                   " r=size(lo,1)*10+size(lo,2);",
                   0.0)
        self.check("a=zeros(0,3);"
                   " [lo,hi]=bounds(a,[3 3]);"
                   " r=size(lo,1)*10+size(lo,2);",
                   3.0)
        # Scalar source is the 1-by-1 case; -0
        # and Inf keep their bits, NaN canonical.
        self.check("x=5; [lo,hi]=bounds(x);"
                   " r=lo+hi*10;", 55.0)
        self.check("x=-0; [lo,hi]=bounds(x);"
                   " r=1/lo+1/hi;", float("-inf"))
        self.check("x=1/0; lo=bounds(x); r=lo;",
                   float("inf"))
        self.check("x=0/0; [lo,hi]=bounds(x);"
                   " r=(lo~=lo)+(hi~=hi)*10;", 11.0)
        self.check("x=5; [lo,hi]=bounds(x,3);"
                   " r=lo+hi*10;", 55.0)

    def test_scalar_context_and_in_place(self):
        # The scalar context compiles for a 1-by-1
        # result; a wider result falls back. The
        # targets are scalar-readable, so r = lo
        # + hi compiles with the runtime shape
        # check, and size(lo) keeps the array.
        self.check("a=[3 1 4]; r=bounds(a)+0;",
                   1.0)
        self.check("a=[3 1 4;0 5 2];"
                   " r=bounds(a)+0;",
                   0.0, path="interpreter")
        self.check("a=[3 1 4;0 5 2];"
                   " r=bounds(a,'all')+0;", 0.0)
        self.check("a=[3 1 4]; [lo,hi]=bounds(a);"
                   " r=lo+hi*10;", 41.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [lo,hi]=bounds(a);"
                   " r=size(lo,1)*10+size(lo,2)"
                   "+lo(2);", 14.0)
        self.check("x=5; r=bounds(x)+0;", 5.0)
        # In place through the scratch, either
        # target, a repeated target keeping the
        # later output, '~' discarding either.
        self.check("a=[3 1 4]; a=bounds(a);"
                   " r=a(1);", 1.0)
        self.check("a=[3 1 4]; [a,hi]=bounds(a);"
                   " r=a(1)+hi*10;", 41.0)
        self.check("a=[3 1 4]; [lo,a]=bounds(a);"
                   " r=lo+a(1)*10;", 41.0)
        self.check("a=[3 1 4]; [lo,lo]=bounds(a);"
                   " r=lo;", 4.0)
        self.check("a=[3 1 4]; [~,hi]=bounds(a);"
                   " r=hi;", 4.0)
        self.check("a=[3 1 4]; [lo,~]=bounds(a);"
                   " r=lo;", 1.0)
        self.check("a=[3 1 4;0 5 2];"
                   " [a,hi]=bounds(a,1);"
                   " r=size(a,1)*10+size(a,2)"
                   "+a(2)+hi(3)*100;", 414.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles sixteen
        # spellings (default, dim 1/2, 'all',
        # vecdim both orders, [] and dim 3
        # identity, includenan, flag order both
        # ways, dimension overwriting either way,
        # the [1 1] empty collapse, in place),
        # source shapes cycle through 0..4 rows
        # and 0..4 columns, and the values are
        # v*2^e with v in -3..3 and e in -2..2,
        # with -0, NaN, +/-Inf, +/-1e308 and
        # 5e-324 injected. Both outputs are
        # folded into two modular hashes by the
        # exact code of step 347, so a
        # one-position or one-bit difference
        # anywhere changes the hash.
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
            " a=zeros(1,1); lo=zeros(1,1);"
            " hi=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,16);"
            " a=zeros(mod(cc,5),mod(cc*3,5));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0,"
            " [lo,hi]=bounds(a);"
            " elseif d==1,"
            " [lo,hi]=bounds(a,1);"
            " elseif d==2,"
            " [lo,hi]=bounds(a,2);"
            " elseif d==3,"
            " [lo,hi]=bounds(a,'all');"
            " elseif d==4,"
            " [lo,hi]=bounds(a,[1 2]);"
            " elseif d==5,"
            " [lo,hi]=bounds(a,[2 1],'includenan');"
            " elseif d==6,"
            " [lo,hi]=bounds(a,[]);"
            " elseif d==7,"
            " [lo,hi]=bounds(a,3);"
            " elseif d==8,"
            " [lo,hi]=bounds(a,'includenan');"
            " elseif d==9,"
            " [lo,hi]=bounds(a,'includenan',"
            "'omitnan');"
            " elseif d==10,"
            " [lo,hi]=bounds(a,2,'omitnan',"
            "'includenan');"
            " elseif d==11,"
            " [lo,hi]=bounds(a,1,2);"
            " elseif d==12,"
            " [lo,hi]=bounds(a,1,'all');"
            " elseif d==13,"
            " [lo,hi]=bounds(a,'all',1);"
            " elseif d==14,"
            " [lo,hi]=bounds(a,[1 1]);"
            " else"
            " [a,hi]=bounds(a,1); lo=a;"
            " end"
            " el=el+numel(lo)+numel(hi);"
            + fold("lo") + fold("hi") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        env = run_source(src).env
        interp = float(env["r"].ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))
        print(f"bounds seeded batch: 4000 cases, "
              f"{int(env['el'].ravel()[0])} output "
              f"elements folded")

    def test_fallbacks_stay_with_interpreter(self):
        # A non-literal dimension, case/space
        # option variants, a matrix-literal and
        # an expression source, logical input.
        self.check("a=[3 1 4]; d=2;"
                   " [lo,hi]=bounds(a,d);"
                   " r=lo+hi*10;",
                   41.0, path="interpreter")
        self.check("a=[3 1 4];"
                   " [lo,hi]=bounds(a,' ALL ');"
                   " r=lo+hi*10;",
                   41.0, path="interpreter")
        self.check("a=[1 0/0 3];"
                   " [lo,hi]=bounds(a,"
                   "' IncludeNaN ');"
                   " r=(lo~=lo);",
                   1.0, path="interpreter")
        self.check("[lo,hi]=bounds([3 1 4]);"
                   " r=lo+hi*10;",
                   41.0, path="interpreter")
        self.check("x=5; [lo,hi]=bounds(x+1);"
                   " r=lo+hi*10;",
                   66.0, path="interpreter")
        self.check("a=[1 2]>1;"
                   " [lo,hi]=bounds(a);"
                   " r=lo+hi*10;",
                   10.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[3 1 4];"
                    " [lo,hi]=bounds(a,0); r=lo;",
                    "a=[3 1 4];"
                    " [lo,hi]=bounds(a,-1); r=lo;",
                    "a=[3 1 4];"
                    " [lo,hi]=bounds(a,1.5); r=lo;",
                    "a=[3 1 4];"
                    " [lo,hi]=bounds(a,[1.5 2]);"
                    " r=lo;",
                    "a=[3 1 4];"
                    " [lo,hi]=bounds(a,'bogus');"
                    " r=lo;",
                    "a=[3 1 4];"
                    " [lo,hi,c]=bounds(a); r=lo;",
                    "[lo,hi]=bounds(); r=lo;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 363 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(50,50); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " t=0; for k=1:200,"
               " [lo,hi]=bounds(a,1);"
               " t=t+lo(1)+hi(50);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-bounds363-") as td:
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
        print(f"bounds hot loop: "
              f"interpreter {interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
