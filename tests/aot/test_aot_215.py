#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for gradient/del2 in the AOT subset
(Plan-2 step 215).

Before this step `a=[1 4 9]; b=gradient(a);` and
`b=del2(a);` fell back to the interpreter: diff
compiled in step 171, trapz/cumtrapz in step 211,
but the derivative pair did not. Now
b = gradient(F) / gradient(F, h) /
gradient(F, hx, hy) and b = del2(U) / del2(U, h) /
del2(U, hx, hy) compile, F/U an array variable
(gradient also a scalar variable, the +0 result)
and each spacing an array variable (a coordinate
vector, or a 1-by-1 step), a scalar variable or a
numeric literal.

Semantics are the interpreter's _gradient_builtin
and ext_fuzz178's del2, probed before implementation
and replicated exactly in double operations: shape
preserved, empty gradient included with its spacing
unvalidated; a vector differentiates along its
length, a matrix gives FX along the columns, one
scalar h serving both dimensions and hy still
validated; one-sided edges, central interior over
x(i+1)-x(i-1) with x the double products i*h for a
scalar step. del2 is the summed second derivatives
over 4, rows then columns, total seeded at +0, the
3-point nonuniform interior formula and linear edge
extrapolation, at least 3 points along every summed
dimension. In place computes aside. Gradient in a
scalar context compiles only for a 1-by-1 source;
del2 has no scalar form. A non-literal spacing
expression, a matrix-literal or nested argument, a
fourth argument, an invalid spacing (zero,
non-finite, repeated or length-mismatched
coordinates), a del2 axis under 3 points and
complex input stay with the interpreter, its errors
standing.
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
from mr import EvalError, run_source

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotGradient215(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_gradient_forms(self):
        self.check("a=[1 4 9 16]; b=gradient(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3467.0)
        self.check("a=[1;4;9;16]; b=gradient(a);"
                   " r=b(2)*10+b(4);", 47.0)
        # Matrix: single output is FX, along columns.
        self.check("a=[1 4 9;2 5 10]; b=gradient(a);"
                   " r=b(1)*100+b(3)*10+b(6);", 345.0)
        # Scalar step: literal, negative, variable,
        # 1-by-1 array; one h serves both dimensions.
        self.check("a=[1 4 9]; b=gradient(a,0.5);"
                   " r=b(2);", 8.0)
        self.check("a=[1 4 9]; b=gradient(a,-2);"
                   " r=b(1);", -1.5)
        self.check("h=0.25; a=[1 4;9 16];"
                   " b=gradient(a,h); r=b(1);", 12.0)
        self.check("x=[2]; a=[1 4 9]; b=gradient(a,x);"
                   " r=b(3);", 2.5)
        # Coordinate vector, either orientation; the
        # interior denominator is x(i+1)-x(i-1), not
        # NumPy's weighted formula.
        self.check("x=[0 1 3]; a=[0 1 9];"
                   " b=gradient(a,x); r=b(1)*100+b(2)*10"
                   "+b(3);", 134.0)
        self.check("x=[0;1;3]; a=[0;1;9];"
                   " b=gradient(a,x); r=b(2);", 3.0)
        # hx and hy: FX uses hx, hy is validated.
        self.check("a=[1 4 9;2 5 10]; x=[0 1 3];"
                   " y=[0 2]; b=gradient(a,x,y);"
                   " r=b(2);", 3.0)
        self.check("a=[1 4;9 16]; b=gradient(a,2,0.5);"
                   " r=b(1);", 1.5)
        # In place, target also the spacing array.
        self.check("a=[1 4 9 16]; a=gradient(a);"
                   " r=a(3);", 6.0)
        self.check("x=[0 1 3]; a=[0 1 9];"
                   " x=gradient(a,x); r=x(2);", 3.0)

    def test_del2_forms(self):
        # MathWorks anchor: 4*del2(p) =
        # [1 1 1 2 -4 9 22].
        self.check("a=[1 3 6 10 16 18 29]; b=del2(a);"
                   " r=b(1)*4*100+b(5)*4*10+b(7)*4;",
                   82.0)
        self.check("a=[1;3;6;10;16;18;29]; b=del2(a);"
                   " r=b(6)*4;", 9.0)
        # U = x.^2+y.^2 gives del2(U) = 1 everywhere.
        self.check("a=[2 5 10;5 8 13;10 13 18];"
                   " b=del2(a); r=b(1)+b(5)+b(9);", 3.0)
        # Scalar spacing, literal and variable and
        # 1-by-1 array.
        self.check("a=[1 4 9 16]; b=del2(a,0.5);"
                   " r=b(2);", 2.0)
        self.check("h=2; a=[1 4 9;2 5 10;3 6 11];"
                   " b=del2(a,h); r=b(5);", 0.125)
        self.check("x=[0.5]; a=[1 4 9]; b=del2(a,x);"
                   " r=b(2);", 2.0)
        # Coordinate vector for a vector, hx/hy for a
        # matrix and for vectors.
        self.check("x=[0 1 3 6]; a=[0 1 9 36];"
                   " b=del2(a,x); r=b(2);", 0.5)
        self.check("a=[2 5 10;5 8 13;10 13 18];"
                   " x=[0 1 2]; b=del2(a,x,x); r=b(5);",
                   1.0)
        self.check("a=[1 4 9 16]; x=[0 1 2 3];"
                   " b=del2(a,x,1); r=b(2);", 0.5)
        self.check("a=[1;4;9;16]; x=[0 1 2 3];"
                   " b=del2(a,1,x); r=b(2);", 0.5)
        # In place.
        self.check("a=[1 4 9;2 5 10;3 6 11];"
                   " a=del2(a); r=a(5);", 0.5)

    def test_scalar_and_empty(self):
        self.check("x=5; b=gradient(x); r=b(1);", 0.0)
        self.check("x=-0; b=gradient(x,2); r=1/b(1);",
                   math.inf)
        self.check("x=5; r=gradient(x)+1;", 1.0)
        self.check("a=[5]; r=gradient(a)+1;", 1.0)
        self.check("a=[1 2]; r=gradient(a)+0;", 1.0,
                   path="interpreter")
        self.check("a=[1 4 9]; r=del2(a)+0;", 0.5,
                   path="interpreter")
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            src = (f"a={shape}; b=gradient(a);"
                   " r=numel(b)+size(b,1)*10+size(b,2);")
            expected = float(run_source(src)
                             .env["r"].ravel()[0])
            self.check(src, expected)
        # Empty gradient does not validate spacing.
        self.check("a=zeros(0,3); b=gradient(a,0);"
                   " r=size(b,2);", 3.0)

    def test_nan_inf_and_signed_zero(self):
        self.check("a=[1/0 1 2]; b=gradient(a); r=b(1);",
                   -math.inf)
        self.check("a=[1/0 -1/0 0]; b=gradient(a);"
                   " r=b(2);")
        self.check("a=[-0 -0 -0]; b=gradient(a);"
                   " r=1/b(2);", math.inf)
        self.check("a=[5e-324 0 5e-324]; b=gradient(a);"
                   " r=b(2);", 0.0)
        self.check("a=[1 1/0 3]; b=del2(a); r=b(2);")
        self.check("a=[-0 -0 -0]; b=del2(a); r=1/b(2);",
                   math.inf)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling gradient/del2 x unit step /
        # scalar step / coordinate vector / hx+hy /
        # 1-by-1 spacing / in place; Inf/-Inf/NaN/-0/
        # +0/subnormal injected into the data. Every
        # result element folded into two modular
        # hashes by exact sign/exponent/significand
        # code (as test_aot_211); equal hashes and
        # disp output against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,8)-4; if v>=0, v=v+1; end"
            " t=mod(s,89);"
            " e=mod(s,61)-30;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=5e-324;"
            " elseif t==6, x=0; end"
            " a(k)=x; end"
            " xc=zeros(1,nc);"
            " for k=1:nc, xc(k)=k*0.5+mod(c+k,3)*0.1; end"
            " xr=zeros(1,nr);"
            " for k=1:nr, xr(k)=k*0.75+mod(c+k,3)*0.1; end"
            " h=mod(c,7)-3+0.125;"
            " xs=[0.5];"
            " d=mod(c,16);"
            " bad2=(nr==1||nc==1)&&max(nr,nc)<3"
            "||(nr>1&&nc>1&&(nr<3||nc<3));"
            " if d==0, b=gradient(a);"
            " elseif d==1, b=gradient(a,h);"
            " elseif d==2, b=gradient(a,xc);"
            " elseif d==3"
            " if nr==1||nc==1, b=gradient(a,h);"
            " else b=gradient(a,xc,xr); end"
            " elseif d==4, b=gradient(a,0.25);"
            " elseif d==5, a=gradient(a); b=a;"
            " elseif d==6, b=gradient(a,xs);"
            " elseif d==7, b=gradient(a,-0.5);"
            " elseif bad2, b=gradient(a);"
            " elseif d==8, b=del2(a);"
            " elseif d==9, b=del2(a,h);"
            " elseif d==10, b=del2(a,xc,xr);"
            " elseif d==11, b=del2(a,0.25);"
            " elseif d==12, a=del2(a); b=a;"
            " elseif d==13, b=del2(a,xs);"
            " elseif d==14, b=del2(a,-0.5);"
            " else b=gradient(a,2); end"
            " h1=mod(h1*1000003+size(b,1)*100+size(b,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(b,1)*100+size(b,2),"
            "1000000007);"
            " for k=1:numel(b)"
            " x=b(k);"
            " if x~=x, code=4000001; sg=0; ex=0;"
            " elseif x==1/0, code=4000002; sg=0; ex=0;"
            " elseif x==-1/0, code=4000003; sg=0; ex=0;"
            " elseif x==0, code=4000004; sg=(1/x<0); ex=0;"
            " else sg=(x<0); ex=floor(log(abs(x))/log(2));"
            " mant=abs(x)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
            " end end"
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

    def test_fallbacks_stay_with_interpreter(self):
        self.check("b=gradient([1 4 9]); r=b(2);", 4.0,
                   path="interpreter")
        self.check("a=[1 4 9]; b=gradient(gradient(a));"
                   " r=b(2);", path="interpreter")
        self.check("h=0.5; a=[1 4 9];"
                   " b=gradient(a,h+1); r=b(1);", 2.0,
                   path="interpreter")
        self.check("function y=gradient(x)\n y=x+1;\nend\n"
                   "a=[1 2]; b=gradient(a); r=b(1);", 2.0,
                   path="interpreter")
        self.check("gradient=[10 20 30]; r=gradient(2);",
                   20.0)
        value, path = run_aot(
            "a=[2+1i 4 9]; b=gradient(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 4 9]; b=gradient(a,0); r=b(1);",
                    "x=[0 0 1]; a=[1 4 9];"
                    " b=gradient(a,x); r=b(1);",
                    "x=[0 1]; a=[1 4 9];"
                    " b=gradient(a,x); r=b(1);",
                    "a=[1 4 9]; b=gradient(a,1,2); r=b(1);",
                    "a=[1 2]; b=del2(a); r=b(1);",
                    "a=[5]; b=del2(a); r=b(1);",
                    "a=[1 2 3;4 5 6]; b=del2(a); r=b(1);",
                    "x=[0 1 2]; a=[1 4 9;2 5 10;"
                    "3 6 11]; b=del2(a,x); r=b(1);",
                    "a=zeros(0,3); b=del2(a); r=b(1);",
                    "a=[1 4 9]; b=gradient(a,1,2,3);"
                    " r=b(1);",
                    "b=gradient(); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,2000); x=zeros(1,2000);"
               " for i=1:2000, a(i)=0.9+mod(i*7919,500)/5000;"
               " x(i)=i*0.01; end"
               " s=0; for k=1:30, a(1)=0.9+k/10000;"
               " b=gradient(a,x); c=del2(a,x);"
               " s=s+b(2000)+c(1000); end r=s;")
        interp_value = float(run_source(src)
                             .env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-grad215-") as td:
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
        print(f"gradient/del2 hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
