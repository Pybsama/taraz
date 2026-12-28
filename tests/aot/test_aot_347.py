#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for mink/maxk in the AOT subset (step 347).

Neither name was in aot.py before this step (the set
family entered at 287, movmean/movsum at 191,
cummin/cummax at 179/183). Now
b = mink(a, k[, dim][, 'ComparisonMethod', method])
/ maxk(...) and [b, i] = mink/maxk(...) and the
scalar-source forms compile, and the names in a
scalar context compile only for a 1-by-1 result.

Semantics are the interpreter's, probed before
implementation: the k smallest / largest along the
first non-singleton dimension or a literal dim,
fewer when k passes the extent, values in sorted
order with i the stable original positions along
that dimension, ties keeping input order, +0 and
-0 tying, NaN omitted unless k reaches past the
non-NaN elements and then last in both directions,
'ComparisonMethod' 'abs' ordering by magnitude with
the positive of an equal-magnitude pair first
ascending and the negative first descending (-0
counting as positive), a
literal dim >= 3 the identity copy with i all
ones, empty shapes keeping the untouched extent,
every element of b a bit copy. In place and
repeated targets compute aside in scratch first. A
fractional, zero, negative, non-literal or
over-large k or dim, a doubled dim, an unknown or
case/space-variant option, a matrix-literal,
nested, string or expression source, and complex
or logical input stay with the interpreter.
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
class TestAotKextreme347(unittest.TestCase):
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
        self.check("a=[30 10 20 10]; [b,i]=maxk(a,2);"
                   " r=b(1)*1000+b(2)*100+i(1)*10+i(2);",
                   32013.0)
        self.check("a=[30 10 20 10]; [b,i]=mink(a,3);"
                   " r=b(1)*10000+b(2)*1000+b(3)*100"
                   "+i(1)*10+i(3);", 112023.0)
        # Column default dim, k past the extent.
        self.check("a=[30;10;20]; [b,i]=mink(a,5);"
                   " r=size(b,1)*100+size(b,2)*10+b(3)"
                   "+i(3);", 341.0)
        # Explicit dim on a matrix, both ways.
        self.check("a=[1 9 2;8 3 7]; [b,i]=maxk(a,2,1);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10"
                   "+b(2,2);", 8193.0)
        self.check("a=[1 9 2;8 3 7]; [b,i]=maxk(a,2,2);"
                   " r=b(1,1)*1000+b(1,2)*100+b(2,1)*10"
                   "+b(2,2);", 9287.0)
        self.check("a=[1 9 2;8 3 7]; b=mink(a,1,2);"
                   " r=b(1)*10+b(2);", 13.0)
        # dim >= 3: identity copy, i all ones.
        self.check("a=[3 1;2 4]; [b,i]=maxk(a,2,3);"
                   " r=b(2,2)*100+b(1,2)*10+i(2,2);",
                   411.0)
        # NaN omitted, then last when k reaches it,
        # both directions; i keeps its position.
        self.check("a=[3 0/0 1 0/0 2]; [b,i]=maxk(a,3);"
                   " r=b(1)*100+b(3)*10+i(3);", 313.0)
        self.check("a=[3 0/0 1 0/0 2]; [b,i]=maxk(a,4);"
                   " r=i(3)*10+(b(4)~=b(4));", 31.0)
        self.check("a=[3 0/0 1]; [b,i]=mink(a,3);"
                   " r=i(1)*100+i(2)*10+i(3);", 312.0)
        # 'abs': magnitude order, positive of an
        # equal pair first ascending, negative
        # first descending.
        self.check("a=[-2 2 -2 2];"
                   " [b,i]=maxk(a,4,'ComparisonMethod',"
                   "'abs');"
                   " r=i(1)*1000+i(2)*100+i(3)*10+i(4);",
                   1324.0)
        self.check("a=[-2 2];"
                   " [b,i]=mink(a,2,'ComparisonMethod',"
                   "'abs'); r=i(1)*10+i(2);", 21.0)
        self.check("a=[-5 1 -3];"
                   " [b,i]=mink(a,2,'ComparisonMethod',"
                   "'abs'); r=b(1)*10+b(2);", 7.0)
        # Method before dim; a repeated method's
        # later reading stands.
        self.check("a=[-5 1;2 -3];"
                   " [b,i]=maxk(a,1,'ComparisonMethod',"
                   "'abs',2); r=b(1)*10+b(2);", -53.0)
        self.check("a=[-5 1];"
                   " [b,i]=maxk(a,1,'ComparisonMethod',"
                   "'abs','ComparisonMethod','real');"
                   " r=b(1);", 1.0)
        # +0/-0 tie in input order, bits kept
        # (1/b reads the sign).
        self.check("a=[0 -0]; [b,i]=maxk(a,2);"
                   " r=i(1)*10+i(2)+1/b(2);",
                   float("-inf"))
        self.check("a=[-0 0]; [b,i]=mink(a,2);"
                   " r=1/b(1);", float("-inf"))
        # Inf extremes.
        self.check("a=[1/0 5 -1/0]; [b,i]=mink(a,2);"
                   " r=i(1)*10+i(2);", 32.0)
        # A scalar source.
        self.check("x=5; [b,i]=maxk(x,3);"
                   " r=b(1)*10+i(1);", 51.0)
        self.check("x=-0; b=mink(x,1); r=1/b(1);",
                   float("-inf"))

    def test_multi_output_and_empty(self):
        self.check("a=[3 1 2]; [~,i]=maxk(a,2);"
                   " r=i(1)*10+i(2);", 13.0)
        self.check("a=[3 1 2]; [b,~]=maxk(a,2);"
                   " r=b(1)*10+b(2);", 32.0)
        # A repeated target keeps the later output.
        self.check("a=[3 1 2]; [b,b]=maxk(a,2);"
                   " r=b(1)*10+b(2);", 13.0)
        # Empty shapes keep the untouched extent.
        self.check("a=zeros(0,3); [b,i]=maxk(a,2,2);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        self.check("a=zeros(3,0); [b,i]=maxk(a,2,1);"
                   " r=size(b,1)*10+size(b,2);", 20.0)
        self.check("a=zeros(0,3); [b,i]=mink(a,2);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(0,0); [b,i]=mink(a,2);"
                   " r=size(b,1)*10+size(b,2);", 0.0)

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles.
        self.check("x=5; r=maxk(x,2)+1;", 6.0)
        self.check("a=[3 1 2]; r=maxk(a,1)+0;", 3.0)
        self.check("a=[3;1]; r=mink(a,1)+0;", 1.0)
        self.check("a=[3 1;2 4]; r=maxk(a,1,3)+0;",
                   path="interpreter")
        self.check("a=[3 1 2]; r=maxk(a,2)+0;", 3.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[3 1 2]; [a,i]=maxk(a,2);"
                   " r=a(1)*100+a(2)*10+i(2);", 323.0)
        self.check("a=[3 1 2]; [b,a]=maxk(a,2);"
                   " r=b(1)*100+a(1)*10+a(2);", 313.0)
        self.check("a=[3 1 2 0]; a=mink(a,3);"
                   " r=a(1)*100+a(2)*10+a(3);", 12.0)
        self.check("a=[3 1;2 4]; [a,a]=maxk(a,1,2);"
                   " r=a(1)*10+a(2);", 12.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (mink/maxk, dim 1/2/3/default, 'abs',
        # in place, single output), source shapes
        # cycle through 0..4 rows and 1..4
        # columns, k cycles 1..5, and the values
        # are v*2^e with v in -3..3 and e in
        # -2..2, with -0, NaN, +/-Inf, +/-1e308
        # and 5e-324 injected. Both outputs are
        # folded into two modular hashes by the
        # exact code of step 343, so a one-position
        # or one-bit difference anywhere changes
        # the hash. Equal hashes and equal element
        # count against the interpreter.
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
            " ii=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(mod(cc,5),1+mod(cc*3,4));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 8)) +
            " end"
            " if d==0, [out,ii]=mink(a,2);"
            " elseif d==1, [out,ii]=maxk(a,3,1);"
            " elseif d==2, [out,ii]=mink(a,1,2);"
            " elseif d==3, [out,ii]=maxk(a,5,3);"
            " elseif d==4,"
            " [out,ii]=maxk(a,2,'ComparisonMethod',"
            "'abs');"
            " elseif d==5,"
            " [out,ii]=mink(a,4,2,'ComparisonMethod',"
            "'abs');"
            " elseif d==6, [a,ii]=maxk(a,2); out=a;"
            " else out=mink(a,3); ii=out;"
            " end"
            " el=el+numel(out)+numel(ii);"
            + fold("out") + fold("ii") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"]
                       .ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=maxk(3,1);\n"
                   "function y=maxk(x,k)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("maxk=[7 8]; r=maxk(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x 1 x+1];"
                   " [b,i]=maxk(a,2);"
                   " y=b(1)*10+i(2);\nend\n", 31.0)

    def test_fallbacks_stay_with_interpreter(self):
        self.check("a=[3 1 2]; r=sum(maxk(a,2));",
                   5.0, path="interpreter")
        self.check("a=[3 1 2]; disp(maxk(a,2)); r=1;",
                   1.0, path="interpreter")
        self.check("a=[3 1 2]; maxk(a,2); r=1;",
                   1.0, path="interpreter")
        # A matrix-literal source and a non-literal
        # k stay with the interpreter.
        self.check("[b,i]=maxk([3 1 2],2);"
                   " r=b(1)*10+b(2);",
                   32.0, path="interpreter")
        self.check("a=[3 1 2]; k=2; [b,i]=maxk(a,k);"
                   " r=b(1)*10+b(2);",
                   32.0, path="interpreter")
        # Case/space option variants normalise in
        # the interpreter.
        self.check("a=[-5 1];"
                   " [b,i]=maxk(a,1,' comparisonmethod ',"
                   "' ABS '); r=b(1);",
                   -5.0, path="interpreter")
        # Char input is the interpreter's.
        self.check("[b,i]=maxk('ba',1); r=i(1);",
                   1.0, path="interpreter")
        # Complex input is the interpreter's
        # (magnitude/phase order), never the real
        # subset's.
        self.check("a=[1+2i 2]; [b,i]=maxk(a,1);"
                   " r=i(1);", 1.0, path="interpreter")
        # Logical input never enters the real
        # subset.
        self.check("a=[true false true];"
                   " [b,i]=maxk(a,2); r=b(1);",
                   1.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("b=maxk(); r=1;",
                    "a=[1 2]; b=maxk(a); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,0); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,-1); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,1.5); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,1,0); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,1,1,2); r=1;",
                    "a=[1 2]; [b,i]=maxk(a,1,'Bogus');"
                    " r=1;",
                    "a=[1 2];"
                    " [b,i]=maxk(a,1,'ComparisonMethod');"
                    " r=1;",
                    "a=[1 2];"
                    " [b,i]=maxk(a,1,'ComparisonMethod',"
                    "'bogus'); r=1;",
                    "a=[1 2]; [b,i,c]=maxk(a,1); r=1;",
                    "[b,i]=maxk(y,1); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 347 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,500); s=12345;"
               " for i=1:numel(a)"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,1000)/10; end"
               " t=0; for k=1:1000,"
               " [b,ii]=maxk(a,10);"
               " t=t+b(1)+b(10)+ii(1);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-kextreme347-") as td:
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
        print(f"maxk hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
