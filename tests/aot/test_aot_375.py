#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cross in the AOT subset (step 375).

cross was uncompiled: `a=[1 2 3]; b=[4 5 6];
c=cross(a,b); r=c(2);` fell back to the
interpreter (dot compiled since step 371, kron
since 283). Now c = cross(a, b) and
c = cross(a, b, dim) with a literal dim
compile, operands array variables or scalar
variables / numeric literals.

Semantics are the interpreter's _cross_builtin,
probed before implementation: the operands must
have the same shape, the operating dimension is
the first extent of size 3 (dim 1 winning a
3-by-3 pair) or a literal dim whose extent is
3, the result keeps the operands' exact shape
(empty 3-by-0 / 0-by-3 included), and each
component is the difference of the two cyclic
products in long double, rounded once, so
cross([0 1e200 1e200], [0 1e200 1e200]) is
[0 0 0], not Inf - Inf. In place computes
aside. A shape mismatch, no extent of size 3,
and a literal dim >= 3 fall back at run time so
the interpreter's error stands, as do a
non-literal, zero, negative or fractional dim,
a matrix-literal, nested, string or expression
operand, a wrong argument count, and complex or
logical input, and an array or user function
named cross keeps its meaning. The result is
never 1-by-1, so the name in a scalar context
stays with the interpreter. The sign of a NaN
created by 0/0 itself already differs between
the paths (pre-existing, as dot's step noted);
given the same input bits a product NaN keeps
its sign, Inf * 0 included.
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
class TestAotCross375(unittest.TestCase):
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

    def test_vector_and_matrix_forms(self):
        # Row, column, 3-by-n (dim 1), n-by-3
        # (dim 2), each default and literal dim.
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=cross(a,b);"
                   " r=c(1)*100+c(2)*10+c(3);", -243.0)
        self.check("a=[1;2;3]; b=[4;5;6];"
                   " c=cross(a,b); r=c(2);", 6.0)
        self.check("a=[1 2;3 4;5 6];"
                   " b=[7 8;9 10;11 12];"
                   " c=cross(a,b);"
                   " r=c(1,1)*100+c(2,2)*10+c(3,2)"
                   "+size(c,1)*1000+size(c,2);",
                   2030.0)
        self.check("a=[1 2;3 4;5 6];"
                   " b=[7 8;9 10;11 12];"
                   " c=cross(a,b,1); r=c(2,1);", 24.0)
        self.check("a=[1 2 3;4 5 6];"
                   " b=[7 8 9;10 11 12];"
                   " c=cross(a,b);"
                   " r=c(1,2)*10+c(2,3)"
                   "+size(c,1)*100+size(c,2);", 317.0)
        self.check("a=[1 2 3;4 5 6];"
                   " b=[7 8 9;10 11 12];"
                   " c=cross(a,b,2); r=c(2,1);", -6.0)
        # A 3-by-3 pair operates down dim 1 by
        # default; dim 2 crosses the rows.
        self.check("a=eye(3);"
                   " b=[0 1 0;0 0 1;1 0 0];"
                   " c=cross(a,b);"
                   " r=c(1,1)*10+c(2,2)*100+c(3,3);",
                   0.0)
        self.check("a=[1 0 0;0 1 0;0 0 1];"
                   " b=[0 0 1;1 0 0;0 1 0];"
                   " c=cross(a,b); r=c(3,1);", 1.0)
        self.check("a=[1 0 0;0 1 0;0 0 1];"
                   " b=[0 0 1;1 0 0;0 1 0];"
                   " c=cross(a,b,2); r=c(1,2);", -1.0)
        # Empty shapes keep their extents.
        self.check("a=zeros(3,0); b=zeros(3,0);"
                   " c=cross(a,b);"
                   " r=size(c,1)*10+size(c,2);", 30.0)
        self.check("a=zeros(0,3); b=zeros(0,3);"
                   " c=cross(a,b);"
                   " r=size(c,1)*10+size(c,2);", 3.0)
        self.check("a=zeros(3,0); b=zeros(3,0);"
                   " c=cross(a,b,1);"
                   " r=size(c,1)*10+size(c,2);", 30.0)
        self.check("a=zeros(0,3); b=zeros(0,3);"
                   " c=cross(a,b,2);"
                   " r=size(c,1)*10+size(c,2);", 3.0)
        # Operands unmodified; repeated use.
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=cross(a,b); d=cross(b,a);"
                   " r=c(2)+d(2)*10+a(2)*100+b(2);",
                   151.0)
        # Inside a user function body.
        self.check("function y=f(x), a=[x 2 3];"
                   " b=[4 5 6]; c=cross(a,b);"
                   " y=c(2); end"
                   " r=f(1)+f(0)*10;", 126.0)
        # An array or a user function named cross
        # keeps the interpreter's meaning.
        self.check("cross=[10 20 30]; r=cross(2);",
                   20.0)
        self.check("function y=cross(x),"
                   " y=x+100; end r=cross(5);", 105.0)

    def test_extreme_and_signed_values(self):
        # Long-double products: cancelling
        # extremes stay exact, a lone overflow
        # saturates, subnormal products underflow
        # to +0, and Inf * 0 is the negative NaN
        # bit for bit.
        self.check("a=[0 1e200 1e200];"
                   " b=[0 1e200 1e200];"
                   " c=cross(a,b); r=c(1);", 0.0)
        self.check("a=[1e308 1e308 0];"
                   " b=[1e308 1e308 0];"
                   " c=cross(a,b); r=c(3);", 0.0)
        self.check("a=[1e308 0 0]; b=[0 1e308 0];"
                   " c=cross(a,b); r=c(3);", math.inf)
        self.check("a=[5e-324 0 0];"
                   " b=[0 5e-324 0];"
                   " c=cross(a,b); r=c(3);", 0.0)
        value, path = run_aot(
            "a=[1/0 1 0]; b=[0 0 0];"
            " c=cross(a,b); r=c(3);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         "fff8000000000000")
        self.check("a=[0/0 1 0]; b=[0 0 1];"
                   " c=cross(a,b); r=c(2);")
        # A -0 component keeps its sign; the
        # mirrored difference is +0.
        self.check("a=[0 -0 0]; b=[0 0 1];"
                   " c=cross(a,b); r=1/c(1);",
                   -math.inf)
        self.check("a=[0 0 -0]; b=[0 1 0];"
                   " c=cross(a,b); r=1/c(1);",
                   math.inf)

    def test_in_place_and_reassignment(self):
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " a=cross(a,b); r=a(2);", 6.0)
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " b=cross(a,b); r=b(3);", -3.0)
        self.check("a=[1 2;3 4;5 6];"
                   " b=[7 8;9 10;11 12];"
                   " a=cross(a,b); r=a(2,2);", 24.0)
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=[9 9]; c=cross(a,b);"
                   " r=c(1)+size(c,2)*10;", 27.0)
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=cross(a,b); c=cross(b,a);"
                   " r=c(2);", -6.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (3-by-7 default and dim 1, 5-by-3
        # default and dim 2, 3-by-3 default and
        # dim 2, row, column). The operands start
        # from seeded values
        # (mod(s,2000001)-1000000)/997 and drift by
        # a vectorised affine step each case, so
        # every case crosses fresh mantissas, with
        # -0, Inf, NaN, 1e200, -1e308 and 5e-324
        # injected into rotating slots. Every
        # element of every result and both extents
        # are hashed bit for bit (sign, exponent,
        # mantissa code; a NaN maps to a sentinel,
        # the 0/0 NaN sign being a pre-existing
        # path difference, not cross's), so any
        # other one-bit difference anywhere
        # changes the hashes against the
        # interpreter. The eight forms hold
        # 21/21/15/15/9/9/3/3 elements: 48000 over
        # the 4000 cases.
        hash_body = (
            " el=el+numel(c);"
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
            " end")
        drift = (
            " a3=a3*1.0001; a3=a3+0.01;"
            " b3=b3*0.9999; b3=b3-0.02;"
            " aR=aR*0.9998; aR=aR+0.03;"
            " bR=bR*1.0002; bR=bR-0.01;"
            " a33=a33*1.0003; a33=a33-0.02;"
            " b33=b33*0.9997; b33=b33+0.01;"
            " ar=ar*1.0001; ar=ar-0.03;"
            " br=br*0.9999; br=br+0.02;"
            " ac=ac*0.9998; ac=ac-0.01;"
            " bc=bc*1.0002; bc=bc+0.03;"
            " if mod(cc,997)==0, a3(1)=-0;"
            " elseif mod(cc,991)==0, b3(2)=1/0;"
            " elseif mod(cc,983)==0, aR(1)=0/0;"
            " elseif mod(cc,977)==0, bR(3)=1e200;"
            " elseif mod(cc,971)==0, a33(2)=-1e308;"
            " elseif mod(cc,967)==0, b33(1)=5e-324;"
            " end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " a3=zeros(3,7); b3=zeros(3,7);"
            " aR=zeros(5,3); bR=zeros(5,3);"
            " a33=zeros(3,3); b33=zeros(3,3);"
            " ar=zeros(1,3); br=zeros(1,3);"
            " ac=zeros(3,1); bc=zeros(3,1);"
            " c=zeros(1,3);"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            + fill % (("a3",) * 2)
            + fill % (("b3",) * 2)
            + fill % (("aR",) * 2)
            + fill % (("bR",) * 2)
            + fill % (("a33",) * 2)
            + fill % (("b33",) * 2)
            + fill % (("ar",) * 2)
            + fill % (("br",) * 2)
            + fill % (("ac",) * 2)
            + fill % (("bc",) * 2) +
            " for cc=1:4000"
            + drift +
            " f=mod(cc,8);"
            " if f==0, c=cross(a3,b3);"
            " elseif f==1, c=cross(a3,b3,1);"
            " elseif f==2, c=cross(aR,bR);"
            " elseif f==3, c=cross(aR,bR,2);"
            " elseif f==4, c=cross(a33,b33);"
            " elseif f==5, c=cross(a33,b33,2);"
            " elseif f==6, c=cross(ar,br);"
            " else c=cross(ac,bc); end"
            + hash_body +
            " end"
            " disp(h1); disp(h2); disp(el);"
            " r=h1+h2/1e9+el/1e15;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(
            bits(value),
            bits(float(interp.env["r"].ravel()[0])))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)
        print(f"cross seeded batch: 4000 cases, "
              f"{int(interp.env['el'].ravel()[0])} "
              f"result elements")

    def test_fallbacks_stay_with_interpreter(self):
        # A matrix-literal, expression, nested,
        # logical, complex and string operand, a
        # non-literal dim, a scalar context, and
        # a scalar target retyped.
        self.check("a=[1 2 3]; c=cross(a,[4 5 6]);"
                   " r=c(2);", 6.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=cross(a+0,b); r=c(2);", 6.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=[4 5 6]; d=2;"
                   " c=cross(a,b,d); r=c(2);", 6.0,
                   path="interpreter")
        self.check("a=[true false true];"
                   " b=[1 2 3]; c=cross(a,b);"
                   " r=c(1);", -2.0,
                   path="interpreter")
        value, path = run_aot(
            "a=[1+1i 2 3]; b=[4 5 6];"
            " c=cross(a,b); r=real(c(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, -3.0)
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " r=sum(cross(a,b));", 0.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " c=cross(a,b)+1; r=c(1);", -2.0,
                   path="interpreter")
        self.check("x=9; a=[1 2 3]; b=[4 5 6];"
                   " x=cross(a,b); r=x(2);", 6.0,
                   path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2]; b=[3 4];"
                    " c=cross(a,b); r=1;",
                    "a=[1 2 3]; b=[4;5;6];"
                    " c=cross(a,b); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,1); r=1;",
                    "a=[1;2;3]; b=[4;5;6];"
                    " c=cross(a,b,2); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,3); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,99); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,0); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,1.5); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " [c,d]=cross(a,b); r=c(1);",
                    "a=[1 2 3]; c=cross(a); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,2,9); r=1;",
                    "x=3; y=4; c=cross(x,y); r=1;",
                    "c=cross(3,4); r=1;",
                    "a=[1 2 3]; b=[4 5 6];"
                    " c=cross(a,b,'all'); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 375 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(3,2000); b=zeros(3,2000);"
               " for i=1:6000,"
               " a(i)=1+(mod(i*7919,1000)-500)/1000000;"
               " b(i)=1+(mod(i*104729,1000)-500)"
               "/1000000;"
               " end"
               " s=0; for k=1:2000,"
               " a(1)=1+k/10000000;"
               " c=cross(a,b);"
               " s=s+c(1,2000)+c(3,1); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cross375-") as td:
            bin_path = compile_binary(src, "r",
                                      workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertEqual(
                bits(float(out.stdout.strip())),
                bits(interp_value))
            run_source(src)
            subprocess.run([bin_path],
                           capture_output=True)
            interp_times, binary_times = [], []
            for _ in range(5):
                start = time.perf_counter()
                run_source(src)
                interp_times.append(
                    (time.perf_counter() - start)
                    * 1000.0)
                start = time.perf_counter()
                subprocess.run([bin_path],
                               capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start)
                    * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"cross hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
