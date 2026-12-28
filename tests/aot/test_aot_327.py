#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for blkdiag in the AOT subset
(step 327).

The name was not in aot.py before this step
(hankel / toeplitz entered at 323). Now
b = blkdiag(a, b, ...) and the scalar-operand
forms compile, and the name in a scalar context
compiles only when the result is 1-by-1.

Semantics are the interpreter's, probed before
implementation: the blocks sit on the diagonal
in argument order, the result
sum(rows)-by-sum(cols), every off-block element
+0 and every block element a bit copy, signed
zero included, a scalar block 1-by-1. In place
computes aside. An empty block and a NaN or Inf
element fall back at run time so the
interpreter's own answer stands (it accepts
both), as do no block, a matrix-literal,
nested, string or expression block, and complex
or logical input.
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
class TestAotBlkdiag327(unittest.TestCase):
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
        # Two matrix blocks on the diagonal, +0
        # off the blocks.
        self.check("a=[1 2;3 4]; b=[5 6];"
                   " d=blkdiag(a,b);"
                   " r=d(3,3)*100+d(1,3)*10+d(3,1)"
                   "+size(d,1)*1000+size(d,2)*10000;",
                   43500.0)
        # Vectors and a scalar block, three
        # blocks in argument order.
        self.check("a=[1;2]; b=[3 4 5];"
                   " d=blkdiag(a,b,6);"
                   " r=d(3,2)*100+d(4,5)*10"
                   "+size(d,1)*1000+size(d,2)*10000;",
                   54360.0)
        # One block is itself, shape kept.
        self.check("a=[1 2 3]; d=blkdiag(a);"
                   " r=d(1,3)*10+size(d,1)*100"
                   "+size(d,2)*1000;", 3130.0)
        # The same block twice.
        self.check("a=[1 2;3 4]; d=blkdiag(a,a);"
                   " r=d(3,3)*10+d(4,4);", 14.0)
        # Scalar operands and literals.
        self.check("x=5; d=blkdiag(x); r=d(1,1);", 5.0)
        self.check("x=5; a=[1 2]; d=blkdiag(x,a);"
                   " r=d(2,3)*10+d(1,1);", 25.0)
        self.check("d=blkdiag(7,8); r=d(2,2)*10+d(1,2);",
                   80.0)
        self.check("a=[1 2]; d=blkdiag(a,9);"
                   " r=d(2,3)*10+size(d,1);", 92.0)
        # Signed zero is a bit copy; the
        # off-block padding is +0 (1/x reads the
        # sign).
        self.check("x=-0; d=blkdiag(x,0);"
                   " r=1/d(1,1);", float("-inf"))
        self.check("x=-0; d=blkdiag(x,0);"
                   " r=1/d(1,2);", float("inf"))
        self.check("a=[1 -0]; d=blkdiag(a);"
                   " r=1/d(1,2);", float("-inf"))

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles in a
        # scalar context.
        self.check("x=5; r=blkdiag(x)+1;", 6.0)
        self.check("a=[5]; r=blkdiag(a)+1;", 6.0)
        # A wider result is an array: the whole
        # program falls back.
        self.check("x=5; r=blkdiag(x,x);", 5.0,
                   path="interpreter")
        self.check("a=[1 2]; r=blkdiag(a);", 1.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[1 2;3 4]; b=[5 6];"
                   " a=blkdiag(a,b);"
                   " r=a(3,3)*10+a(1,1);", 51.0)
        self.check("a=[1 2;3 4]; a=blkdiag(a,a);"
                   " r=a(3,3)*10+a(4,4);", 14.0)
        self.check("a=[1;2]; b=[3 4];"
                   " b=blkdiag(a,b); r=b(3,3)*10+b(2,1);",
                   42.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (blkdiag(a,b), blkdiag(a,b,c),
        # blkdiag(a), blkdiag(a,x,b), blkdiag(x,a),
        # in place, blkdiag(b,a), blkdiag(a,b,a)),
        # block shapes cycle through 1..4 extents,
        # and the values are v*2^e with v in -3..3
        # and e in -2..2, with -0, +/-1e308 and
        # 5e-324 injected (NaN/Inf stay out: they
        # fall back). The shape and every element
        # are folded into two modular hashes by
        # the exact code of step 319, so a
        # one-position or one-bit difference
        # anywhere changes the hash. Equal hashes,
        # equal element count and equal disp
        # output against the interpreter.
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
            " elseif t==5, %s=1e308;"
            " elseif t==6, %s=-1e308;"
            " elseif t==7, %s=5e-324; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " v=0; t=0; e=0; d=0; w=0;"
            " a=zeros(1,1); b=zeros(1,1);"
            " c=zeros(1,1); out=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(1+mod(cc,4),1+mod(cc*3,4));"
            " b=zeros(1+mod(cc*7,3),1+mod(cc*5,3));"
            " c=zeros(1+mod(cc*11,2),1+mod(cc*13,2));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 5)) +
            " end"
            " for i=1:numel(b)"
            + (value % (("b(i)",) * 5)) +
            " end"
            " for i=1:numel(c)"
            + (value % (("c(i)",) * 5)) +
            " end"
            + (value % (("w",) * 5)) +
            " if d==0, out=blkdiag(a,b);"
            " elseif d==1, out=blkdiag(a,b,c);"
            " elseif d==2, out=blkdiag(a);"
            " elseif d==3, out=blkdiag(a,w,b);"
            " elseif d==4, out=blkdiag(w,a);"
            " elseif d==5, a=blkdiag(a,b); out=a;"
            " elseif d==6, out=blkdiag(b,a);"
            " else out=blkdiag(a,b,a); end"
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

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=blkdiag(3);\n"
                   "function y=blkdiag(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("blkdiag=[7 8];"
                   " r=blkdiag(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x;x+1]; d=blkdiag(a,x);"
                   " y=d(3,2);\nend\n", 2.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("a=[1 2]; r=sum(sum(blkdiag(a,a)));",
                   6.0,
                   path="interpreter")
        self.check("a=[1 2]; disp(blkdiag(a)); r=1;",
                   1.0, path="interpreter")
        self.check("a=[1 2]; blkdiag(a); r=1;", 1.0,
                   path="interpreter")
        # A matrix-literal or expression block
        # stays with the interpreter.
        self.check("d=blkdiag([1 2],3); r=d(2,3);", 3.0,
                   path="interpreter")
        self.check("a=[1 2]; d=blkdiag(a+1,3);"
                   " r=d(1,1);", 2.0, path="interpreter")
        # Empty blocks and NaN / Inf elements
        # fall back at run time; the interpreter
        # accepts both and its answer stands.
        self.check("a=[]; d=blkdiag(a,1); r=d(1,1);",
                   1.0, path="interpreter")
        self.check("a=zeros(0,3); b=[1 2];"
                   " d=blkdiag(a,b);"
                   " r=d(1,5)*10+size(d,2);", 25.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=[1 2];"
                   " d=blkdiag(a,b);"
                   " r=d(4,2)*10+size(d,1);", 24.0,
                   path="interpreter")
        self.check("a=[1 1/0]; d=blkdiag(a,1);"
                   " r=d(1,2);", float("inf"),
                   path="interpreter")
        self.check("a=[1 0*(1/0)]; d=blkdiag(a,1);"
                   " r=d(2,3);", 1.0,
                   path="interpreter")
        # Complex and logical input never enter
        # the real subset.
        self.check("a=[1+2i 3]; d=blkdiag(a,4);"
                   " r=real(d(1,1));", 1.0,
                   path="interpreter")
        self.check("a=[true false]; d=blkdiag(a,4);"
                   " r=d(1,1);", 1.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("d=blkdiag(); r=1;",
                    "d=blkdiag('ab',1); r=1;",
                    "d=blkdiag({1},2); r=1;",
                    "d=blkdiag(y); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 327 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(20,20);"
               " for i=1:numel(a), a(i)=i; end"
               " t=0; for k=1:2000,"
               " d=blkdiag(a,a,a,a);"
               " t=t+d(1,1)+d(80,80)+d(21,21);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-blkdiag327-") as td:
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
        print(f"blkdiag hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
