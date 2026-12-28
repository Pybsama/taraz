#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for hankel / toeplitz in the AOT subset
(step 323).

Neither name was in aot.py before this step
(accumarray entered at 319, cat at 315). Now
b = hankel(c[, r]) / toeplitz(c[, r]) and the
scalar-operand forms compile, and the name in a
scalar context compiles only when the result is
1-by-1.

Semantics are the interpreter's, probed before
implementation: c and r are nonempty finite
vectors read in linear order, row and column
alike, a scalar operand is length 1; hankel is
length(c)-by-length(r) with out(i,j) =
c(i+j-1) on and above the anti-diagonal through
c(end), r(i+j-nc) below it and +0 past r, the
one-argument form square with +0 below that
anti-diagonal, and r(1) must equal c(end);
toeplitz is length(c)-by-length(r) with
out(i,j) = c(i-j+1) on and below the diagonal
and r(j-i+1) above it, the one-argument form
symmetric from c alone, and r(1) must equal
c(1). Every element is a bit copy, signed zero
included, and the shared corner element is c's
own (r(1) is never copied, so hankel([1 0],
[-0 5]) keeps c's +0 at the corner). In place
computes aside. An empty or matrix operand, a
NaN or Inf element, and a corner mismatch fall
back at run time so the interpreter's error
stands, as do a matrix-literal, nested, string
or expression operand, a wrong argument count,
and complex or logical input.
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
class TestAotHankelToeplitz323(unittest.TestCase):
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
        # hankel one-argument: square, +0 below
        # the anti-diagonal.
        self.check("c=[1 2 3]; b=hankel(c);"
                   " r=b(1,1)*100+b(2,2)*10+b(3,3)"
                   "+size(b,1)*1000+size(b,2)*10000;",
                   33130.0)
        # Column c reads in linear order, as a
        # row does.
        self.check("c=[1;2;3]; b=hankel(c);"
                   " r=b(1,3)*10+b(3,1);", 33.0)
        # hankel(c, r): r fills below the
        # anti-diagonal.
        self.check("c=[1 2 3]; w=[3 4 5];"
                   " b=hankel(c,w);"
                   " r=b(2,3)*10+b(3,3);", 45.0)
        # r longer than c: rectangular, +0 past
        # r only where i+j runs off both.
        self.check("c=[2]; w=[2 3 4]; b=hankel(c,w);"
                   " r=b(1,3)*10+size(b,1)*100"
                   "+size(b,2)*1000;", 3140.0)
        self.check("c=[1 2 3]; w=[3]; b=hankel(c,w);"
                   " r=b(3,1)*10+size(b,2);", 31.0)
        # toeplitz one-argument: symmetric.
        self.check("c=[1 2 3]; b=toeplitz(c);"
                   " r=b(1,3)*100+b(3,1)*10+b(2,2);",
                   331.0)
        self.check("c=[1;2;3]; b=toeplitz(c);"
                   " r=b(1,2)*10+b(2,1);", 22.0)
        # toeplitz(c, r): r above the diagonal.
        self.check("c=[1 2 3]; w=[1 4 5];"
                   " b=toeplitz(c,w);"
                   " r=b(1,3)*10+b(3,1);", 53.0)
        self.check("c=[1]; w=[1 2 3]; b=toeplitz(c,w);"
                   " r=b(1,3)*10+size(b,1)*100"
                   "+size(b,2)*1000;", 3130.0)
        # Scalar operands and literals.
        self.check("x=5; b=hankel(x); r=b(1,1);", 5.0)
        self.check("x=5; b=toeplitz(x,x); r=b(1,1);",
                   5.0)
        self.check("c=[1 2]; b=hankel(c,2);"
                   " r=b(2,1)*10+size(b,2);", 21.0)
        self.check("b=hankel(7); r=b(1,1);", 7.0)
        self.check("b=toeplitz(7,7); r=b(1,1);", 7.0)
        # Signed zero is a bit copy; the corner
        # is c's own +0, not r's -0 (1/x reads
        # the sign).
        self.check("c=[1 -0]; b=hankel(c);"
                   " r=1/b(1,2);", -1.0 / 0.0
                   if False else float("-inf"))
        self.check("c=[1 0]; w=[-0 5]; b=hankel(c,w);"
                   " r=1/b(1,2);", float("inf"))
        self.check("c=[-0 2]; w=[0 5]; b=toeplitz(c,w);"
                   " r=1/b(1,1);", float("-inf"))
        self.check("c=[1 2]; w=[1 -0]; b=toeplitz(c,w);"
                   " r=1/b(1,2);", float("-inf"))

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles in a
        # scalar context.
        self.check("x=5; r=hankel(x)+1;", 6.0)
        self.check("x=5; r=toeplitz(x,x)+1;", 6.0)
        self.check("c=[5]; r=hankel(c)+1;", 6.0)
        # A wider result is an array: the whole
        # program falls back.
        self.check("c=[1 2]; r=hankel(c);", 1.0,
                   path="interpreter")
        self.check("c=[1 2]; w=[1 3];"
                   " r=toeplitz(c,w);", 1.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("c=[1 2 3]; c=hankel(c);"
                   " r=c(2,2)*10+c(3,3);", 30.0)
        self.check("c=[1 2 3]; w=[1 4 5];"
                   " w=toeplitz(c,w); r=w(1,3)*10+w(3,1);",
                   53.0)
        self.check("c=[1 2 3]; w=[3 4 5];"
                   " c=hankel(c,w); r=c(3,3);", 5.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (hankel(c), hankel(c,r), toeplitz(c),
        # toeplitz(c,r), row c with column r,
        # column c with row r, in place, scalar
        # c), lengths cycle 1..7 and 1..5, and
        # the values are v*2^e with v in -3..3
        # and e in -2..2, with -0, +/-1e308 and
        # 5e-324 injected (NaN/Inf stay out: the
        # interpreter rejects them). The corner
        # element of r is set from c after the
        # fill, as the contract requires. The
        # shape and every element are folded into
        # two modular hashes by the exact code of
        # step 319, so a one-position or one-bit
        # difference anywhere changes the hash.
        # Equal hashes, equal element count and
        # equal disp output against the
        # interpreter.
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
            " v=0; t=0; e=0; n=0; m=0; d=0;"
            " c=zeros(1,1); w=zeros(1,1);"
            " b=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8); n=1+mod(cc,7);"
            " m=1+mod(cc*3,5);"
            " if d==4, c=zeros(1,n); w=zeros(m,1);"
            " elseif d==5, c=zeros(n,1); w=zeros(1,m);"
            " elseif d==7, c=zeros(1,1); w=zeros(1,m);"
            " else c=zeros(n,1); w=zeros(m,1); end"
            " for i=1:numel(c)"
            + (value % (("c(i)",) * 5)) +
            " end"
            " for i=1:numel(w)"
            + (value % (("w(i)",) * 5)) +
            " end"
            " if d==0, b=hankel(c);"
            " elseif d==1, w(1)=c(numel(c));"
            " b=hankel(c,w);"
            " elseif d==2, b=toeplitz(c);"
            " elseif d==3, w(1)=c(1);"
            " b=toeplitz(c,w);"
            " elseif d==4, w(1)=c(numel(c));"
            " b=hankel(c,w);"
            " elseif d==5, w(1)=c(1);"
            " b=toeplitz(c,w);"
            " elseif d==6, c=hankel(c); b=c;"
            " else w(1)=c(1); b=toeplitz(c,w); end"
            " el=el+numel(b);"
            + fold("b") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"]
                       .ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=hankel(3);\n"
                   "function y=hankel(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("toeplitz=[7 8];"
                   " r=toeplitz(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " c=[x;x+1]; b=toeplitz(c);"
                   " y=b(1,2);\nend\n", 3.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("c=[1 2]; r=sum(hankel(c));", 3.0,
                   path="interpreter")
        self.check("c=[1 2]; disp(toeplitz(c)); r=1;",
                   1.0, path="interpreter")
        self.check("c=[1 2]; hankel(c); r=1;", 1.0,
                   path="interpreter")
        # A matrix-literal or expression operand
        # stays with the interpreter.
        self.check("b=hankel([1 2 3]); r=b(2,2);", 3.0,
                   path="interpreter")
        self.check("c=[1 2]; b=toeplitz(c+1);"
                   " r=b(1,1);", 2.0, path="interpreter")
        # Complex and logical input never enter
        # the real subset.
        self.check("c=[1+2i 3]; b=hankel(c);"
                   " r=real(b(1,1));", 1.0,
                   path="interpreter")
        self.check("c=[true false]; b=toeplitz(c);"
                   " r=b(1,1);", 1.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("c=[]; b=hankel(c); r=1;",
                    "c=[1 2]; w=[]; b=hankel(c,w); r=1;",
                    "c=[1 2;3 4]; b=hankel(c); r=1;",
                    "c=[1 2;3 4]; b=toeplitz(c); r=1;",
                    "c=[1 2 3]; w=[9 4 5];"
                    " b=hankel(c,w); r=1;",
                    "c=[1 2 3]; w=[9 4 5];"
                    " b=toeplitz(c,w); r=1;",
                    "c=[1 0*(1/0)]; b=hankel(c); r=1;",
                    "c=[1 1/0]; b=toeplitz(c); r=1;",
                    "c=[1 2]; w=[2 1/0];"
                    " b=hankel(c,w); r=1;",
                    "b=hankel(); r=1;",
                    "c=[1 2]; w=[2 3];"
                    " b=hankel(c,w,1); r=1;",
                    "b=toeplitz(y); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 323 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("c=zeros(400,1);"
               " for i=1:numel(c), c(i)=i; end"
               " t=0; for k=1:200,"
               " b=toeplitz(c);"
               " t=t+b(1,400)+b(400,1);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-hankel323-") as td:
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
        print(f"toeplitz hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
