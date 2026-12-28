#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for reshape in the AOT subset (step 275).

reshape was uncompiled: `a=[1 2;3 4];
b=reshape(a,1,4); r=b(2);` fell back to the
interpreter. Now b = reshape(a, m, n) /
reshape(a, [m n]) / reshape(a, m) and the
scalar-source forms compile, with m and n
nonnegative integer literals, at most one of
them [] inferred from the element count.

Semantics are the interpreter's _reshape_dims,
probed before implementation and replicated
exactly: the elements keep their column-major
order under the new shape, copied bit for bit
(NaN payload, signed zero, Inf), empty shapes
included; a lone m is m-by-m and a lone [] is
numel-by-1; trailing literal 1 dimensions past
the second are trimmed; in place only the
recorded shape changes. A dimension product
that does not match the element count, an
inferred dimension beside a zero extent, and a
count that does not divide are the
interpreter's errors and fall back at run time
so they stand; the name in a scalar context
compiles only for a 1-by-1 result. A
fractional, negative, non-literal or over-large
dimension, a doubled [], a third dimension
past 1 (a 3-D result), a size vector mixed
with other dimensions, a matrix-literal or
nested source, and complex input stay with the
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
class TestAotReshape275(unittest.TestCase):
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
        # Column-major order under every shape.
        self.check("a=[1 2;3 4]; b=reshape(a,1,4);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1324.0)
        self.check("a=[1 2;3 4]; b=reshape(a,4,1);"
                   " r=b(2)*10+b(3)+size(b,1);", 36.0)
        self.check("a=[1 2;3 4]; b=reshape(a,[],1);"
                   " r=b(3)+size(b,1)*10;", 42.0)
        self.check("a=[1 2;3 4]; b=reshape(a,1,[]);"
                   " r=b(3)+size(b,2)*10;", 42.0)
        self.check("a=[1 2;3 4]; b=reshape(a,2,[]);"
                   " r=b(2,2)+size(b,2)*10;", 24.0)
        self.check("a=[1 2;3 4]; b=reshape(a,[],2);"
                   " r=b(2,2)+size(b,1)*10;", 24.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[]);"
                   " r=size(b,1)*10+size(b,2)+b(4);", 45.0)
        self.check("a=[1 2 3 4]; b=reshape(a,2);"
                   " r=b(2,1)*10+b(1,2);", 23.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[2 2]);"
                   " r=b(2,1)*10+b(1,2);", 23.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[2;2]);"
                   " r=b(2,1)*10+b(1,2);", 23.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[2]);"
                   " r=size(b,1)*10+size(b,2);", 22.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[1 4]);"
                   " r=b(3);", 3.0)
        # Trailing literal 1 dimensions trim away.
        self.check("a=[1 2 3 4]; b=reshape(a,2,2,1);"
                   " r=b(2,2)+size(b,3);", 5.0)
        self.check("a=[1 2 3 4]; b=reshape(a,2,2,1,1);"
                   " r=b(2,2);", 4.0)
        self.check("a=[1 2 3 4]; b=reshape(a,[2 2 1]);"
                   " r=b(2,2);", 4.0)
        # The source is unmodified; the result feeds
        # other compiled forms.
        self.check("a=[1 2;3 4]; b=reshape(a,1,4);"
                   " r=sum(b)+a(2,2);", 14.0)
        self.check("a=[1 2;3 4]; b=reshape(a,4,1);"
                   " c=flip(b); r=c(1);", 4.0)
        # Bit-for-bit copies: -0, Inf, denormal.
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=reshape(a,1,4); r=1/b(1);",
                   -math.inf)
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=reshape(a,4,1); r=b(3);", math.inf)
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=reshape(a,1,4); r=b(2)/5e-324;",
                   1.0)
        self.check("a=[0/0 2]; b=reshape(a,2,1); r=b(1);")

    def test_in_place_and_reassignment(self):
        self.check("a=[1 2;3 4]; a=reshape(a,1,4);"
                   " r=a(2)*10+size(a,2);", 34.0)
        self.check("a=[1 2 3 4];"
                   " for k=1:10, a=reshape(a,2,2);"
                   " a=reshape(a,1,4); end r=a(3);", 3.0)
        self.check("a=[1 2 3 4]; b=reshape(a,2,2);"
                   " b=reshape(a,1,4); r=b(4)+size(b,1);",
                   5.0)
        # In place to an empty shape and back is
        # impossible (the count is fixed), but the
        # empty shape itself stands in place.
        self.check("a=zeros(0,3); a=reshape(a,3,0);"
                   " r=size(a,1)*10+size(a,2);", 30.0)

    def test_empty_shapes(self):
        self.check("a=zeros(0,3); b=reshape(a,3,0);"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(0,3); b=reshape(a,0,5);"
                   " r=size(b,1)*10+size(b,2);", 5.0)
        self.check("a=zeros(1,0); b=reshape(a,0,1);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=zeros(0,0); b=reshape(a,0,0);"
                   " r=size(b,1)+size(b,2);", 0.0)
        self.check("a=zeros(0,3); b=reshape(a,[]);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=zeros(0,3); b=reshape(a,[],1);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=zeros(0,3); b=reshape(a,[],5);"
                   " r=size(b,1)*10+size(b,2);", 5.0)
        self.check("a=zeros(0,3); b=reshape(a,5,[]);"
                   " r=size(b,1)*10+size(b,2);", 50.0)
        self.check("a=zeros(0,3); b=reshape(a,0);"
                   " r=size(b,1)+size(b,2);", 0.0)

    def test_scalar_source_and_context(self):
        for tail in ("1,1", "1", "[]", "[],1", "1,[]",
                     "[1 1]", "1,1,1"):
            self.check(f"x=5; b=reshape(x,{tail});"
                       " r=b(1)+size(b,1)*10+size(b,2);",
                       16.0)
        self.check("x=-0; b=reshape(x,1,1); r=1/b(1);",
                   -math.inf)
        self.check("x=1/0; b=reshape(x,[]); r=b(1);",
                   math.inf)
        self.check("x=5; b=reshape(x,1,1); c=reshape(b,[]);"
                   " r=c(1);", 5.0)
        # Scalar context compiles only at 1-by-1.
        self.check("a=[7]; r=reshape(a,1,1)+1;", 8.0)
        self.check("a=[7]; r=reshape(a,[])+1;", 8.0)
        self.check("x=7; r=reshape(x,1,[])+1;", 8.0)
        self.check("a=[1 2]; r=reshape(a,1,2)+1;",
                   2.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded array cases plus 1000 seeded
        # scalar-source cases in one compiled
        # program: every element of every result
        # and both extents are hashed bit for bit
        # (sign, exponent, mantissa code), so a
        # one-bit difference anywhere changes the
        # printed hashes against the interpreter.
        src = (
            "s=1234567; h1=0; h2=0; a=zeros(3,4);"
            " code=0; sg=0; ex=0; mant=0; x=0; y=0;"
            " for c=1:4000"
            " for i=1:12"
            " s=mod(s*48271,2147483647);"
            " a(i)=(mod(s,2000001)-1000000)/997;"
            " if mod(c+i,997)==0, a(i)=-0;"
            " elseif mod(c+i,991)==0, a(i)=1/0;"
            " elseif mod(c+i,983)==0, a(i)=0/0;"
            " elseif mod(c+i,977)==0, a(i)=5e-324;"
            " end end"
            " f=mod(c,8);"
            " if f==0, b=reshape(a,2,6);"
            " elseif f==1, b=reshape(a,6,2);"
            " elseif f==2, b=reshape(a,1,[]);"
            " elseif f==3, b=reshape(a,[],1);"
            " elseif f==4, b=reshape(a,[3 4]);"
            " elseif f==5, b=reshape(a,12,1);"
            " elseif f==6, b=reshape(a,3,4,1);"
            " else b=reshape(a,[]); end"
            " h1=mod(h1*1000003+size(b,1)*131"
            "+size(b,2),2147483647);"
            " for t=1:12 x=b(t);"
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
            " end end"
            " for c=1:1000"
            " s=mod(s*48271,2147483647);"
            " x=(mod(s,2000001)-1000000)/997;"
            " if mod(c,331)==0, x=-0;"
            " elseif mod(c,337)==0, x=-1/0; end"
            " f=mod(c,5);"
            " if f==0, b=reshape(x,1,1);"
            " elseif f==1, b=reshape(x,[]);"
            " elseif f==2, b=reshape(x,[],1);"
            " elseif f==3, b=reshape(x,1,[]);"
            " else b=reshape(x,[1 1]); end"
            " y=b(1);"
            " if y~=y, code=4000001; sg=0; ex=0;"
            " elseif y==1/0, code=4000002; sg=0; ex=0;"
            " elseif y==-1/0, code=4000003; sg=0; ex=0;"
            " elseif y==0, code=4000004;"
            " sg=(1/y<0); ex=0;"
            " else sg=(y<0);"
            " ex=floor(log(abs(y))/log(2));"
            " mant=abs(y)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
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
        self.check("r=reshape(3);\n"
                   "function y=reshape(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("reshape=[7 8]; r=reshape(2);", 8.0)
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " b=reshape(x,1,1); y=b(1)+1;\nend\n",
                   4.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dimension, a 3-D result, a
        # size vector mixed with other dimensions,
        # matrix-literal or nested source.
        self.check("a=[1 2;3 4]; m=2; b=reshape(a,m,2);"
                   " r=b(2,1);", 3.0, path="interpreter")
        self.check("a=[1 2 3]; b=reshape(a,1,1,3);"
                   " r=size(b,3);", 3.0,
                   path="interpreter")
        self.check("a=[1 2 3 4 5 6 7 8]; b=reshape(a,[2 2 2]);"
                   " r=size(b,3);", 2.0,
                   path="interpreter")
        self.check("b=reshape([1 2 3 4],2,2); r=b(2,1);",
                   2.0, path="interpreter")
        self.check("a=[1 2 3 4];"
                   " b=reshape(reshape(a,2,2),1,4);"
                   " r=b(3);", 3.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=reshape(a',1,4);"
                   " r=b(2);", 2.0, path="interpreter")
        # A huge empty extent past the compiled
        # dimension cap falls back at run time and
        # the interpreter's shape stands.
        self.check("a=zeros(0,3);"
                   " b=reshape(a,0,3000000000);"
                   " r=size(b,2)/3000000000;",
                   1.0, path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=reshape(a,2,1);"
            " r=real(b(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3.0)

    def test_errors_stand(self):
        for src in ("b=reshape(); r=1;",
                    "a=[1 2]; b=reshape(a); r=1;",
                    "a=[1 2 3 4]; b=reshape(a,3,2); r=1;",
                    "a=[1 2 3 4]; b=reshape(a,0,4); r=1;",
                    "a=[1 2 3 4 5 6]; b=reshape(a,4,[]);"
                    " r=1;",
                    "a=zeros(0,3); b=reshape(a,0,[]); r=1;",
                    "a=zeros(0,3); b=reshape(a,[],0); r=1;",
                    "a=[1 2 3 4]; b=reshape(a,2.5,2);"
                    " r=1;",
                    "a=[1 2 3 4]; b=reshape(a,-1,4); r=1;",
                    "a=[1 2 3 4]; b=reshape(a,[],[]);"
                    " r=1;",
                    "a=[1 2 3 4]; b=reshape(a,[4 1],2);"
                    " r=1;",
                    "x=5; b=reshape(x,1,2); r=b(1);",
                    "x=5; b=reshape(x,2); r=b(1);",
                    "a=[1 2 3 4];"
                    " b=reshape(a,4611686018427387904,1);"
                    " r=1;",
                    "b=reshape(y,1,1); r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 275 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("a=zeros(40,40);"
               " for i=1:1600,"
               " a(i)=1+(mod(i*7919,1000)-500)/1000000;"
               " end"
               " s=0; for k=1:5000, a(1)=1+k/10000000;"
               " b=reshape(a,1,[]); c=reshape(b,40,40);"
               " s=s+c(40,40)+b(1600); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-reshape275-") as td:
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
        print(f"reshape hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
