#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for trapz/cumtrapz in the AOT subset
(Plan-2 step 211).

Before this step `a=[1 2 3]; b=trapz(a);` fell back
to the interpreter: diff compiled in step 171 and
every mov* form by step 207, but the trapezoidal
pair did not. Now trapz(Y) / cumtrapz(Y),
trapz(Y, dim) / cumtrapz(Y, dim) with a literal dim
1 or 2, trapz(X, Y[, dim]) / cumtrapz(X, Y[, dim])
with X an array variable (a coordinate vector, or
a 1-by-1 spacing) and trapz(h, Y[, dim]) /
cumtrapz(h, Y[, dim]) with h a scalar variable or
literal compile, assignment and scalar-expression
forms alike, and a scalar source is +0.

Semantics are the interpreter's _trapz_builtin,
probed before implementation and replicated
exactly: long-double segments, width (x(i+1)-x(i)
in long double, 1 without X, the difference of the
double products (i+1)*h and i*h for a scalar
spacing, as its arange(n)*h has it) times the
endpoint sum over 2, so trapz([0 1], [1e308 1e308])
is 1e308, not Inf. cumtrapz is the sequential
long-double cumsum seeded with the first segment
itself, so a -0 segment stays -0; trapz is NumPy's
pairwise long-double sum of the segments, except
along dimension 1 of a matrix with more than one
slice, where NumPy's outer reduction is the plain
sequential sum from +0 (probed: the pairwise order
disagrees there, the sequential never does) -- both
orders replicated, so an Inf/-Inf endpoint pair is
the negative NaN and an all -0 segment sum is +0.
trapz reduces the operating dimension to 1 (the
0-by-0 source is the 1-by-1 zero, other empty
shapes keep the reduced shape), cumtrapz preserves
the shape with a leading 0, the no-dimension form
works along the first non-singleton dimension, and
in place computes aside. A two-argument X/Y or h/Y
form whose Y is 1-by-1 at run time falls back, the
interpreter reading that Y as the dimension; dim
>= 3 (its zeros shape), a non-literal dimension or
spacing expression, a matrix-literal or nested
argument, a non-vector or length-mismatched X, a
non-finite spacing and complex input stay with the
interpreter, its errors standing. The sign of a
NaN created by 0/0 itself already differs between
compiled code and interpreter (pre-existing, as
cumsum's step 163 note has it); given the same
input bits the segment NaN keeps its sign, pinned
here through the Inf/-Inf pair.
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

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotTrapz211(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        # Bitwise, NaN sign included: the negative NaN
        # of an Inf/-Inf pair and the signed zeros are
        # part of the semantics pinned here.
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_trapz_forms(self):
        self.check("a=[1 2 3]; b=trapz(a); r=b(1);", 4.0)
        self.check("a=[1;2;3]; b=trapz(a); r=b(1);", 4.0)
        # Matrix: default dim 1 gives a row, dim 2 a
        # column; the reduced dimension is 1, never
        # dropped.
        self.check("a=[1 2;3 4]; b=trapz(a);"
                   " r=b(1)*10+b(2)+size(b,1)*100"
                   "+size(b,2);", 125.0)
        self.check("a=[1 2;3 4]; b=trapz(a,2);"
                   " r=b(1)*10+b(2)+size(b,1)*100"
                   "+size(b,2);", 219.5)
        # A dimension of extent 1 integrates to zeros
        # of the reduced shape.
        self.check("a=[1 2 3]; b=trapz(a,1);"
                   " r=b(1)+b(2)+b(3)+size(b,2);", 3.0)
        self.check("a=[1;2;3]; b=trapz(a,2);"
                   " r=b(1)+b(2)+b(3)+size(b,1);", 3.0)
        # Coordinate vector, either orientation, and
        # with a dimension.
        self.check("x=[0 2 3]; y=[1 1 1]; b=trapz(x,y);"
                   " r=b(1);", 3.0)
        self.check("x=[0;2;3]; y=[1 10;1 10;1 10];"
                   " b=trapz(x,y,1); r=b(1)*10+b(2);",
                   60.0)
        self.check("x=[0 2 3]; y=[1 1 1;2 2 2];"
                   " b=trapz(x,y,2); r=b(1)*10+b(2);",
                   36.0)
        # Scalar spacing: literal, negative literal,
        # scalar variable, 1-by-1 array.
        self.check("y=[1 2 3]; b=trapz(2,y); r=b(1);",
                   8.0)
        self.check("y=[1 2 3]; b=trapz(-0.5,y,2);"
                   " r=b(1);", -2.0)
        self.check("h=0.25; y=[1 2 3]; b=trapz(h,y);"
                   " r=b(1);", 1.0)
        self.check("x=[5]; y=[1 2 3]; b=trapz(x,y);"
                   " r=b(1);", 20.0)
        # The spacing widths are the differences of
        # the double products i*h, not h itself.
        self.check("y=[1 1 1 1]; b=trapz(0.1,y); r=b(1);")
        # In place, target also X.
        self.check("a=[1 2 3 4]; a=trapz(a,2); r=a(1);",
                   7.5)
        self.check("x=[0 1 3]; y=[2 2 2]; x=trapz(x,y);"
                   " r=x(1);", 6.0)

    def test_cumtrapz_forms(self):
        self.check("a=[1 2 3]; b=cumtrapz(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 19.0)
        self.check("a=[1 2;3 4]; b=cumtrapz(a);"
                   " r=b(2)*10+b(4);", 23.0)
        self.check("a=[1 2;3 4]; b=cumtrapz(a,2);"
                   " r=b(3)*10+b(4);", 18.5)
        self.check("x=[0 2 3]; y=[1 1 1];"
                   " b=cumtrapz(x,y); r=b(2)*10+b(3);",
                   23.0)
        self.check("h=2; y=[1 2 3]; b=cumtrapz(h,y,2);"
                   " r=b(2)*10+b(3);", 38.0)
        # Shape preserved at extent 1, all zeros.
        self.check("a=[5 6 7]; b=cumtrapz(a,1);"
                   " r=b(1)+b(2)+b(3)+size(b,2);", 3.0)
        # In place: segments read the original series.
        self.check("a=[1 2 3 4]; a=cumtrapz(a);"
                   " r=a(2)*10+a(4);", 22.5)
        self.check("a=[1 2;3 4]; a=cumtrapz(a,2);"
                   " r=a(3)*10+a(4);", 18.5)

    def test_nan_inf_and_signed_zero(self):
        # Long-double segments: no overflow where the
        # exact integral is finite.
        self.check("x=[0 1]; y=[1e308 1e308];"
                   " b=trapz(x,y); r=b(1);", 1e308)
        self.check("y=[1e308 1e308 -1e308];"
                   " b=cumtrapz(y); r=b(3);", 1e308)
        self.check("y=[1e308 1e308]; b=trapz(y); r=b(1);",
                   1e308)
        # Inf/-Inf endpoints: the negative NaN, bits
        # pinned against the interpreter.
        self.check("a=[1/0 -1/0]; b=trapz(a); r=b(1);")
        self.check("a=[1/0 -1/0]; b=cumtrapz(a); r=b(2);")
        value, path = run_aot(
            "a=[1/0 -1/0]; b=trapz(a); r=b(1);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), "fff8000000000000")
        # A lone Inf integrates to Inf of its sign; a
        # zero width beside Inf is NaN.
        self.check("a=[1/0 1]; b=trapz(a); r=b(1);",
                   math.inf)
        self.check("a=[-1/0 1]; b=cumtrapz(a); r=b(2);",
                   -math.inf)
        self.check("x=[1 1]; y=[1/0 1]; b=trapz(x,y);"
                   " r=b(1);")
        # Signed zeros: a -0 segment stays -0 in
        # cumtrapz (seeded cumsum) and sums to +0 in
        # trapz (pairwise from +0); 1/r reads it back.
        self.check("a=[-0 -0]; b=cumtrapz(a); r=1/b(2);",
                   -math.inf)
        self.check("a=[-0 -0]; b=trapz(a); r=1/b(1);",
                   math.inf)
        self.check("x=[1 0]; y=[0 0]; b=cumtrapz(x,y);"
                   " r=1/b(2);", -math.inf)
        self.check("x=[1 0]; y=[0 0]; b=trapz(x,y);"
                   " r=1/b(1);", math.inf)
        # The leading cumtrapz zero is +0 even beside
        # -0 data.
        self.check("a=[-0 -0]; b=cumtrapz(a); r=1/b(1);",
                   math.inf)
        # Subnormal segments scale exactly.
        self.check("a=[5e-324 5e-324]; b=trapz(a);"
                   " r=b(1);", 5e-324)
        self.check("a=[5e-324 0]; b=cumtrapz(a); r=b(2);",
                   0.0)

    def test_scalar_forms(self):
        # Assignment from a scalar source: +0 under
        # either name, NaN and Inf included.
        self.check("x=5; b=trapz(x); r=b(1);", 0.0)
        self.check("x=-0; b=cumtrapz(x); r=1/b(1);",
                   math.inf)
        self.check("x=1/0; b=trapz(x,2); r=b(1);", 0.0)
        # Scalar expression context: 1-by-1 results
        # compile, wider results fall back.
        self.check("a=[1 2 3]; r=trapz(a)+0;", 4.0)
        self.check("a=[5]; r=cumtrapz(a)+1;", 1.0)
        self.check("x=[0 2 3]; y=[1 1 1];"
                   " r=trapz(x,y)+0;", 3.0)
        self.check("h=2; y=[1;2;3]; r=trapz(h,y,1)+0;",
                   8.0)
        self.check("x=5; r=trapz(x)+1;", 1.0)
        self.check("a=[1 2;3 4]; r=trapz(a,2)+0;",
                   1.5, path="interpreter")
        self.check("a=[1 2 3]; r=cumtrapz(a)+0;",
                   0.0, path="interpreter")

    def test_empty_shapes(self):
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("trapz(a)", "cumtrapz(a)",
                         "trapz(a,1)", "trapz(a,2)",
                         "cumtrapz(a,1)", "cumtrapz(a,2)"):
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10+size(b,2);")
                expected = float(run_source(src)
                                 .env["r"].ravel()[0])
                self.check(src, expected)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling trapz/cumtrapz x default/dim
        # 1/dim 2 x unit width/coordinate vector/
        # scalar spacing/1-by-1 spacing, in place
        # included; Inf/-Inf/NaN/-0/+0/subnormal
        # injected into Y and occasionally X, so the
        # segment NaN and signed zeros fire. Every
        # result element folded into two modular
        # hashes by exact sign/exponent/significand
        # code (as test_aot_207, the zero sign folded
        # in); equal hashes and disp output against
        # the interpreter. NaN code is sign-blind
        # here; NaN signs pinned above.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " if nr==1 && nc==1, nc=2; end"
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
            " ne=nr; if nr==1, ne=nc; end"
            " xv=zeros(1,ne);"
            " for k=1:ne, xv(k)=(k-2)*0.5"
            "+mod(c+k,3)*0.25; end"
            " if mod(c,89)==0, xv(1)=1/0;"
            " elseif mod(c,89)==1, xv(1)=0/0; end"
            " xr=zeros(1,nr);"
            " for k=1:nr, xr(k)=(k-1)*0.75-0.5; end"
            " xc=zeros(1,nc);"
            " for k=1:nc, xc(k)=(k-1)*1.25; end"
            " h=mod(c,7)-3+0.125;"
            " xs=[0.5];"
            " d=mod(c,18);"
            " if d==0, b=trapz(a);"
            " elseif d==1, b=cumtrapz(a);"
            " elseif d==2, b=trapz(a,1);"
            " elseif d==3, b=trapz(a,2);"
            " elseif d==4, b=cumtrapz(a,1);"
            " elseif d==5, b=cumtrapz(a,2);"
            " elseif d==6, b=trapz(xc,a,2);"
            " elseif d==7, b=cumtrapz(xr,a,1);"
            " elseif d==8, b=trapz(h,a);"
            " elseif d==9, b=cumtrapz(h,a,2);"
            " elseif d==10, b=trapz(0.25,a,1);"
            " elseif d==11, a=cumtrapz(a); b=a;"
            " elseif d==12, a=trapz(a,2); b=a;"
            " elseif d==13, b=trapz(xv,a);"
            " elseif d==14, b=cumtrapz(xv,a);"
            " elseif d==15, a=trapz(a,1); b=a;"
            " elseif d==16, b=cumtrapz(-0.5,a);"
            " else b=trapz(xs,a,2); end"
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

    def test_seeded_wide_bitwise(self):
        # Widths past the 128 pairwise block boundary
        # in every summation order: a long vector
        # (pairwise), a 300-by-4 matrix along dim 1
        # (NumPy's sequential outer reduction) and
        # dim 2 (pairwise per row), a 4-by-300 matrix
        # along dim 2, coordinate-vector and spacing
        # forms, cumtrapz throughout.
        fold = (
            " for k=1:numel(b)"
            " q=b(k);"
            " if q~=q, code=4000001; sg=0; ex=0;"
            " elseif q==1/0, code=4000002; sg=0; ex=0;"
            " elseif q==-1/0, code=4000003; sg=0; ex=0;"
            " elseif q==0, code=4000004; sg=(1/q<0); ex=0;"
            " else sg=(q<0); ex=floor(log(abs(q))/log(2));"
            " mant=abs(q)/2^ex;"
            " while mant>=2, mant=mant/2; ex=ex+1; end"
            " while mant<1, mant=mant*2; ex=ex-1; end"
            " code=round(mant*4503599627370496); end"
            " h1=mod(h1*1000003+mod(code,2147483647)"
            "+sg*7+ex+2000,2147483647);"
            " h2=mod(h2*999983+mod(code,1000000007)"
            "+sg*13+ex+2000,1000000007);"
            " end")
        src = (
            "s=123456789; h1=0; h2=0;"
            " a=zeros(1,600); x=zeros(1,600);"
            " for k=1:600"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,16)-8; if v>=0, v=v+1; end"
            " a(k)=v*2^(mod(s,41)-20);"
            " x(k)=k*0.1+mod(k,7)*0.01; end"
            " a(7)=0/0; a(300)=-0; a(599)=5e-324;"
            " b=trapz(a);" + fold +
            " b=cumtrapz(a);" + fold +
            " b=trapz(x,a);" + fold +
            " b=cumtrapz(0.1,a);" + fold +
            " m=zeros(300,4);"
            " for k=1:1200"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,12)-6; if v>=0, v=v+1; end"
            " m(k)=v*2^(mod(s,41)-20); end"
            " b=trapz(m,1);" + fold +
            " b=trapz(m,2);" + fold +
            " b=cumtrapz(m,1);" + fold +
            " w=zeros(4,300);"
            " for k=1:1200"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,12)-6; if v>=0, v=v+1; end"
            " w(k)=v*2^(mod(s,41)-20); end"
            " b=trapz(w,2);" + fold +
            " b=trapz(w);" + fold +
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
        # dim >= 3 is the interpreter's zeros shape.
        self.check("a=[1 2;3 4]; b=trapz(a,3);"
                   " r=b(1)+size(b,1)*10+size(b,2);",
                   22.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=cumtrapz(a,3); r=b(4);",
                   0.0, path="interpreter")
        # Non-literal dimension, spacing expression,
        # matrix-literal and nested arguments.
        self.check("a=[1 2;3 4]; d=2; b=trapz(a,d);"
                   " r=b(1);", 1.5, path="interpreter")
        self.check("h=0.5; a=[1 2 3]; b=trapz(h+1,a);"
                   " r=b(1);", 6.0, path="interpreter")
        self.check("b=trapz([1 2 3]); r=b(1);", 4.0,
                   path="interpreter")
        self.check("a=[1 2 3]; b=trapz(cumtrapz(a));"
                   " r=b(1);", path="interpreter")
        # A 1-by-1 Y in the two-argument X/Y and h/Y
        # forms is the interpreter's dimension.
        self.check("x=[0 1]; y=[3]; b=trapz(x,y);"
                   " r=b(1)+size(b,2);", 2.0,
                   path="interpreter")
        self.check("h=2; y=[3]; b=trapz(h,y); r=b(1);",
                   0.0, path="interpreter")
        # A user function of the same name keeps the
        # interpreter's meaning.
        self.check("function y=trapz(x)\n y=x+1;\nend\n"
                   "a=[1 2]; b=trapz(a); r=b(1);", 2.0,
                   path="interpreter")
        # An array of the same name indexes, compiled
        # as any array indexing is.
        self.check("trapz=[10 20 30]; r=trapz(2);", 20.0)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 4]; b=trapz(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            run_source("a=[2+1i 4]; b=trapz(a);"
                       " r=b(1);").env["r"].ravel()[0])

    def test_errors_stand(self):
        for src in ("x=[0 1 2]; y=[1 2]; b=trapz(x,y);"
                    " r=b(1);",
                    "x=[0 1;2 3]; y=[1 2]; b=trapz(x,y);"
                    " r=b(1);",
                    "x=zeros(0,0); y=[1 2]; b=trapz(x,y);"
                    " r=b(1);",
                    "h=1/0; y=[1 2]; b=trapz(h,y); r=b(1);",
                    "x=[1/0]; y=[1 2]; b=cumtrapz(x,y);"
                    " r=b(1);",
                    "a=[1 2 3]; b=trapz(a,0); r=b(1);",
                    "a=[1 2 3]; b=trapz(a,2.5); r=b(1);",
                    "a=[1 2 3]; b=trapz(a,1,2,3); r=b(1);",
                    "a=[1 2 3]; b=trapz(a,[]); r=b(1);",
                    "b=trapz(); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before this
        # step the source fell back, so the interpreter
        # time is the pre-change time.
        src = ("a=zeros(1,2000); x=zeros(1,2000);"
               " for i=1:2000, a(i)=0.9+mod(i*7919,500)/5000;"
               " x(i)=i*0.01; end"
               " s=0; for k=1:30, a(1)=0.9+k/10000;"
               " b=cumtrapz(x,a);"
               " s=s+b(2000)+trapz(x,a); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-trapz211-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path], capture_output=True,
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
                subprocess.run([bin_path], capture_output=True)
                binary_times.append(
                    (time.perf_counter() - start) * 1000.0)
            interp_ms = statistics.median(interp_times)
            binary_ms = statistics.median(binary_times)
        print(f"trapz/cumtrapz hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
