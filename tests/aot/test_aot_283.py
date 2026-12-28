#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for kron in the AOT subset (step 283).

kron was uncompiled: `a=[1 2;3 4];
b=[0 5;6 7]; c=kron(a,b); r=c(3,4);` fell
back to the interpreter. Now b = kron(a, b)
and the scalar-operand forms compile, each
operand an array variable or a scalar
variable / numeric literal.

Semantics are the interpreter's broadcast
product, probed before implementation and
replicated exactly: the result is
(ar*br)-by-(ac*bc) with
out(i*br+ii, j*bc+jj) = a(i,j)*b(ii,jj),
each product the one IEEE multiplication
(signed zero, Inf, NaN), empty shapes
included; a scalar operand is 1-by-1, so
kron(x, b) scales b and kron(a, x) scales a;
in place computes aside. A product extent
past the compiled dimension cap falls back
at run time so the interpreter's own answer
or error stands; the name in a scalar
context compiles only for a 1-by-1 result.
A matrix-literal, nested, string or
expression operand, a wrong argument count,
and complex or logical input stay with the
interpreter.
"""
import contextlib
import io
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
class TestAotKron283(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it (the sign of a NaN created
        # by 0/0 itself already differs between the
        # paths, pre-existing and not this step's).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)

    def test_array_forms(self):
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " c=kron(a,b);"
                   " r=c(3,4)*10+size(c,1)*10+size(c,2);",
                   244.0)
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " c=kron(b,a); r=c(4,4);", 28.0)
        self.check("a=[1 2 3]; b=[10;20];"
                   " c=kron(a,b);"
                   " r=c(2,3)*10+size(c,1)*10+size(c,2);",
                   623.0)
        self.check("a=[10;20]; b=[1 2 3];"
                   " c=kron(a,b); r=c(2,3);", 60.0)
        self.check("a=[1 2;3 4]; c=kron(a,a);"
                   " r=c(4,4)*10+size(c,1);", 164.0)
        # Operands unmodified; the result feeds
        # other compiled forms.
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " c=kron(a,b);"
                   " r=sum(sum(c))+a(2,2)+b(2,2);",
                   191.0)
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " c=kron(a,b); d=flip(c); r=d(1,1);",
                   18.0)
        # Signed zero, Inf, denormal products.
        self.check("a=[-0 1/0]; b=[-1 0];"
                   " c=kron(a,b); r=1/c(1);", math.inf)
        self.check("a=[-0 1/0]; b=[-1 0];"
                   " c=kron(a,b); r=1/c(2);", -math.inf)
        self.check("a=[5e-324]; b=[2];"
                   " c=kron(a,b); r=c(1)/5e-324;", 2.0)
        self.check("a=[0/0 2]; b=[3];"
                   " c=kron(a,b); r=c(2);", 6.0)
        self.check("a=[0/0]; b=[2]; c=kron(a,b); r=c(1);")

    def test_in_place_and_reassignment(self):
        self.check("a=[1 2;3 4]; a=kron(a,a);"
                   " r=a(4,4)*10+size(a,1);", 164.0)
        self.check("a=[1 2]; b=[3;4]; b=kron(a,b);"
                   " r=b(2,2)*10+size(b,1)*10+size(b,2);",
                   102.0)
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " a=kron(a,b); r=a(3,4);", 20.0)
        self.check("a=[1 2;3 4]; b=[0 5;6 7];"
                   " c=kron(a,b); c=kron(b,a);"
                   " r=c(4,4);", 28.0)
        # In place to an empty shape stands.
        self.check("a=[1 2;3 4]; b=zeros(0,2);"
                   " a=kron(a,b);"
                   " r=size(a,1)*10+size(a,2);", 4.0)

    def test_empty_shapes(self):
        self.check("a=zeros(0,3); b=[1 2;3 4];"
                   " c=kron(a,b);"
                   " r=size(c,1)*10+size(c,2);", 6.0)
        self.check("a=[1 2;3 4]; b=zeros(0,3);"
                   " c=kron(a,b);"
                   " r=size(c,1)*10+size(c,2);", 6.0)
        self.check("a=zeros(2,0); b=zeros(0,5);"
                   " c=kron(a,b);"
                   " r=size(c,1)*10+size(c,2);", 0.0)
        self.check("a=zeros(0,0); b=[1 2];"
                   " c=kron(a,b);"
                   " r=size(c,1)*10+size(c,2);", 0.0)
        self.check("a=zeros(3,0); b=zeros(2,4);"
                   " c=kron(a,b);"
                   " r=size(c,1)*10+size(c,2);", 60.0)

    def test_scalar_operands_and_context(self):
        self.check("x=5; b=[1 2;3 4]; c=kron(x,b);"
                   " r=c(2,2)*10+size(c,1)*10+size(c,2);",
                   222.0)
        self.check("x=5; b=[1 2;3 4]; c=kron(b,x);"
                   " r=c(2,2);", 20.0)
        self.check("x=5; y=3; c=kron(x,y);"
                   " r=c(1)+size(c,1)*10+size(c,2);",
                   26.0)
        self.check("c=kron(2,3); r=c(1);", 6.0)
        self.check("a=[1 2]; c=kron(a,3); r=c(2);", 6.0)
        self.check("a=[1 2]; c=kron(-2,a); r=c(2);",
                   -4.0)
        self.check("x=-0; b=[-1 2]; c=kron(x,b);"
                   " r=1/c(1);", math.inf)
        self.check("x=1/0; b=[2]; c=kron(x,b); r=c(1);",
                   math.inf)
        self.check("x=5; b=zeros(0,3); c=kron(x,b);"
                   " r=size(c,1)*10+size(c,2);", 3.0)
        # Scalar context compiles only at 1-by-1.
        self.check("a=[7]; b=[6]; r=kron(a,b)+1;", 43.0)
        self.check("x=7; r=kron(x,2)+1;", 15.0)
        self.check("x=7; y=2; r=kron(x,y)+1;", 15.0)
        self.check("a=[1 2]; b=[3]; r=kron(a,b);",
                   3.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded array-array cases plus 1000
        # seeded scalar-operand cases in one
        # compiled program: every element of every
        # result and both extents are hashed bit
        # for bit (sign, exponent, mantissa code),
        # so a one-bit difference anywhere changes
        # the printed hashes against the
        # interpreter. Array forms hold
        # 72/72/144/36/20/20/60/24 elements (224000
        # over the 4000 cases); scalar forms
        # 12/12/1/12/12 (9800 over the 1000):
        # 233800 elements compared.
        hash_body = (
            " h1=mod(h1*1000003+size(c,1)*131"
            "+size(c,2),2147483647);"
            " for t=1:numel(c) x=c(t);"
            " if x~=x, code=4000001; sg=0; ex=0;"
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
        fill = (
            " for i=1:numel(%s)"
            " s=mod(s*48271,2147483647);"
            " %s(i)=(mod(s,2000001)-1000000)/997;"
            " if mod(cyc+i,997)==0, %s(i)=-0;"
            " elseif mod(cyc+i,991)==0, %s(i)=1/0;"
            " elseif mod(cyc+i,983)==0, %s(i)=0/0;"
            " elseif mod(cyc+i,977)==0, %s(i)=5e-324;"
            " end end")
        src = (
            "s=987654321; h1=0; h2=0;"
            " a=zeros(3,4); b=zeros(2,3);"
            " u=zeros(1,5); v=zeros(4,1);"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " for cyc=1:4000"
                        + fill % (("a",) * 6)
            + fill % (("b",) * 6)
            + fill % (("u",) * 6)
            + fill % (("v",) * 6) +
            " f=mod(cyc,8);"
            " if f==0, c=kron(a,b);"
            " elseif f==1, c=kron(b,a);"
            " elseif f==2, c=kron(a,a);"
            " elseif f==3, c=kron(b,b);"
            " elseif f==4, c=kron(u,v);"
            " elseif f==5, c=kron(v,u);"
            " elseif f==6, c=kron(a,u);"
            " else c=kron(v,b); end"
            + hash_body +
            " end"
            " for cyc=1:1000"
                        " s=mod(s*48271,2147483647);"
            " x=(mod(s,2000001)-1000000)/997;"
            " if mod(cyc,331)==0, x=-0;"
            " elseif mod(cyc,337)==0, x=-1/0; end"
            + fill % (("a",) * 6) +
            " f=mod(cyc,5);"
            " if f==0, c=kron(x,a);"
            " elseif f==1, c=kron(a,x);"
            " elseif f==2, c=kron(x,x);"
            " elseif f==3, c=kron(a,3);"
            " else c=kron(-2,a); end"
            + hash_body +
            " end"
            " disp(h1); disp(h2); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=kron(3);\n"
                   "function y=kron(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("kron=[7 8]; r=kron(2);", 8.0)
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " b=kron(x,x); y=b(1)+1;\nend\n",
                   10.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Matrix-literal, nested or expression
        # operand; scalar target retyped.
        self.check("c=kron([1 2],[3 4]); r=c(2);",
                   4.0, path="interpreter")
        self.check("a=[1 2]; c=kron(a,a+1); r=c(2);",
                   3.0, path="interpreter")
        self.check("a=[1 2;3 4]; c=kron(a',a);"
                   " r=c(1,1);", 1.0,
                   path="interpreter")
        self.check("x=5; x=kron(x,x); r=x(1);",
                   25.0, path="interpreter")
        # A product extent past the compiled
        # dimension cap falls back at run time and
        # the interpreter's empty shape stands.
        self.check("a=zeros(50000,0);"
                   " b=zeros(50000,3); c=kron(a,b);"
                   " r=size(c,1)/1000000000;",
                   2.5, path="interpreter")
        self.check("a=zeros(0,50000);"
                   " b=zeros(3,50000); c=kron(a,b);"
                   " r=size(c,2)/1000000000;",
                   2.5, path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=[1]; c=kron(a,b);"
            " r=real(c(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3.0)

    def test_errors_stand(self):
        for src in ("c=kron(); r=1;",
                    "a=[1 2]; c=kron(a); r=1;",
                    "a=[1 2]; c=kron(a,a,a); r=1;",
                    "a=[1 2]; c=kron(a,'x'); r=1;",
                    "c=kron(y,z); r=c(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 283 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("a=zeros(12,12); b=zeros(12,12);"
               " for i=1:144,"
               " a(i)=1+(mod(i*7919,1000)-500)/1000000;"
               " b(i)=1+(mod(i*104729,1000)-500)/1000000;"
               " end"
               " s=0; for k=1:3000, a(1)=1+k/10000000;"
               " c=kron(a,b);"
               " s=s+c(144,144)+c(13,13); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-kron283-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertEqual(bits(float(out.stdout.strip())),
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
        print(f"kron hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
