#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for interp1 in the AOT subset
(Plan-2 step 219).

Before this step `x=[0 1 2]; v=[0 10 40];
q=[0.5]; b=interp1(x,v,q);` fell back to the
interpreter: gradient/del2 compiled in step 215,
trapz/cumtrapz in step 211, but interpolation did
not. Now b = interp1(x, v, xq) and b = interp1(v, xq)
compile, the three-argument form with an optional
exact 'linear' / 'nearest' / 'next' / 'previous'
method and 'extrap' or a scalar fill value after
it; x, v and xq are array variables, or scalar
variables / numeric literals as 1-by-1 values.

Semantics are the interpreter's _interp1_builtin
and _interp_column, probed before implementation
and replicated exactly in double operations: x a
finite distinct vector in any order, sorted with
the rows of v permuted; v a matrix whose rows are
the samples or a vector of their count; the
two-argument form takes x = 1..n over the rows of
v or along a row vector. A one-column v keeps
xq's shape, a matrix v gives one column per series
over xq read column-major. Linear is
v0*(1-t)+v1*t over the clipped segment, an exact
knot keeping its own value beside a NaN; nearest
compares the two double distances, a tie taking
the larger x; next/previous take the bracketing
sample. Outside the domain the canonical NaN,
'extrap' the end segment or end value, a fill
value only for finite queries, and a non-finite
query the canonical NaN under every form. In
place computes aside; interp1 in a scalar context
compiles only for a 1-by-1 result. 'spline' /
'pchip' / 'cubic' / 'v5cubic' / 'makima',
case/space method variants, a matrix-literal,
nested or expression argument, a non-scalar fill,
repeated or misordered options and complex input
stay with the interpreter, as do at run time a
non-vector, empty, non-finite or repeated x and a
v whose rows do not match it, its errors standing.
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
class TestAotInterp1219(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_linear_forms(self):
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[-1 0 0.5 2 3];"
                   " b=interp1(x,v,q);"
                   " r=b(2)*100+b(3)*10+b(4);", 90.0)
        # Unsorted and decreasing x: sorted, v rows
        # permuted with it.
        self.check("x=[2 0 1]; v=[40 0 10]; q=[0.5 1.5];"
                   " b=interp1(x,v,q); r=b(1)*10+b(2);",
                   75.0)
        self.check("x=[2;1;0]; v=[40;10;0]; q=[0.5];"
                   " b=interp1(x,v,q); r=b(1);", 5.0)
        # Matrix v: one column per series, xq read
        # column-major, result numel(xq)-by-columns.
        self.check("x=[0;1;2]; v=[0 100;10 110;40 140];"
                   " q=[0.5;1.5]; b=interp1(x,v,q);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   8675.0)
        self.check("x=[0 1]; v=[0 10;5 15]; q=0.5;"
                   " b=interp1(x,v,q);"
                   " r=size(b,1)*100+size(b,2)*10+b(2);",
                   132.5)
        # xq shape kept for a one-column v.
        self.check("x=[0 1 2]; v=[0;10;40];"
                   " q=[0.5 1.5;-1 2];"
                   " b=interp1(x,v,q);"
                   " r=b(1)*100+b(3)*10+b(4);", 790.0)
        # Scalar x, v and xq as 1-by-1 values; a
        # one-sample x with a row v is two series.
        self.check("b=interp1(5,7,5); r=b(1);", 7.0)
        self.check("x=5; v=[7 8]; q=[5 6];"
                   " b=interp1(x,v,q);"
                   " r=b(1)*100+b(3)*10+size(b,1);",
                   782.0)
        self.check("x=[0 1]; v=[0 10];"
                   " b=interp1(x,v,0.5); r=b(1);", 5.0)
        # In place: target is xq, then v.
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[0.5 1.5]; q=interp1(x,v,q);"
                   " r=q(2);", 25.0)
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " v=interp1(x,v,x); r=v(3);", 40.0)

    def test_two_argument_form(self):
        self.check("v=[0 10 40]; q=[1 1.5 3 4];"
                   " b=interp1(v,q); r=b(2)*10+b(3);",
                   90.0)
        self.check("v=[0;10;40]; q=[1.5];"
                   " b=interp1(v,q); r=b(1);", 5.0)
        self.check("v=[0 100;10 110;40 140];"
                   " q=[1.5 2.5]; b=interp1(v,q);"
                   " r=b(4);", 125.0)
        self.check("v=[7]; q=[1 2]; b=interp1(v,q);"
                   " r=b(1);", 7.0)
        self.check("v=[0 10 40]; b=interp1(v,1.5);"
                   " r=b(1);", 5.0)

    def test_methods_and_extrapolation(self):
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[0.4 0.5 0.6 1.5];"
                   " b=interp1(x,v,q,'nearest');"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1140.0)
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[0 0.5 1 2];"
                   " b=interp1(x,v,q,'next');"
                   " r=b(2)*10+b(4);", 140.0)
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[0 0.5 1 2];"
                   " b=interp1(x,v,q,'previous');"
                   " r=b(3)*10+b(4);", 140.0)
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[-1 3];"
                   " b=interp1(x,v,q,'linear','extrap');"
                   " r=b(1)*10+b(2);", -30.0)
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[-1 3];"
                   " b=interp1(x,v,q,'nearest','extrap');"
                   " r=b(1)*10+b(2);", 40.0)
        self.check("x=[0 1]; v=[0 10]; q=[-1 2];"
                   " b=interp1(x,v,q,'next','extrap');"
                   " r=b(1)*10+b(2);", 10.0)
        self.check("x=[0 1]; v=[0 10]; q=[-1 2];"
                   " b=interp1(x,v,q,'previous','extrap');"
                   " r=b(1)*10+b(2);", 10.0)
        # 'extrap' or a fill with no method named;
        # fill as literal, scalar variable and 1-by-1
        # array variable.
        self.check("x=[0 1]; v=[0 10]; q=[2];"
                   " b=interp1(x,v,q,'extrap'); r=b(1);",
                   20.0)
        self.check("x=[0 1]; v=[0 10]; q=[2];"
                   " b=interp1(x,v,q,99); r=b(1);", 99.0)
        self.check("x=[0 1]; v=[0 10]; q=[2]; f=-3;"
                   " b=interp1(x,v,q,'linear',f);"
                   " r=b(1);", -3.0)
        self.check("x=[0 1]; v=[0 10]; q=[2]; f=[99];"
                   " b=interp1(x,v,q,'linear',f);"
                   " r=b(1);", 99.0)
        self.check("x=[0 1]; v=[0 10]; q=[2];"
                   " b=interp1(x,v,q,'linear',-0);"
                   " r=1/b(1);", -math.inf)
        # One sample: inside and 'extrap' give its
        # value, a fill lands outside.
        self.check("x=[5]; v=[7]; q=[5 6];"
                   " b=interp1(x,v,q,'linear','extrap');"
                   " r=b(2);", 7.0)
        self.check("x=[5]; v=[7]; q=[5 6];"
                   " b=interp1(x,v,q,'linear',-3);"
                   " r=b(2);", -3.0)

    def test_scalar_context_and_empty(self):
        self.check("x=[0 1]; v=[0 10];"
                   " r=interp1(x,v,0.5)+0;", 5.0)
        self.check("x=[0 1]; v=[0 10]; q=[0.5 1];"
                   " r=interp1(x,v,q)+0;", 5.0,
                   path="interpreter")
        self.check("x=[0 1]; v=[0 10;5 15];"
                   " r=interp1(x,v,0.5)+0;", 2.5,
                   path="interpreter")
        # Empty xq: shape kept, or 0-by-columns for a
        # matrix v; x and v still validated.
        self.check("x=[0 1]; v=[0 10]; q=zeros(0,3);"
                   " b=interp1(x,v,q);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("x=[0 1]; v=[0 10;5 15];"
                   " q=zeros(2,0); b=interp1(x,v,q);"
                   " r=size(b,1)*10+size(b,2);", 2.0)

    def test_nan_inf_and_signed_zero(self):
        # Outside and non-finite queries are the
        # canonical NaN under every form.
        self.check("x=[0 1 2]; v=[0 10 40];"
                   " q=[-1 3]; b=interp1(x,v,q);"
                   " r=b(1);")
        self.check("x=[0 1]; v=[0 10]; q=[1/0];"
                   " b=interp1(x,v,q,'linear','extrap');"
                   " r=b(1);")
        self.check("x=[0 1]; v=[0 10]; q=[0/0];"
                   " b=interp1(x,v,q,'linear',99);"
                   " r=b(1);")
        # A NaN in v poisons only its own segment;
        # exact knots keep their own value.
        self.check("x=[0 1 2]; v=[0 0/0 40];"
                   " q=[0 0.5 2]; b=interp1(x,v,q);"
                   " r=b(1)*10+b(3);", 40.0)
        # (The sign of a NaN created by 0/0 itself
        # already differs between compiled code and
        # interpreter, pre-existing as steps 163/211
        # record; the poisoned segment is NaN either
        # way, and the seeded batch folds NaN by
        # class, not sign.)
        value, path = run_aot(
            "x=[0 1 2]; v=[0 0/0 40]; q=[0.5];"
            " b=interp1(x,v,q); r=b(1);", "r")
        self.assertEqual(path, "compiled")
        self.assertTrue(math.isnan(value))
        # Signed zeros at knots and between them.
        self.check("x=[0 1 2]; v=[-0 0 -0];"
                   " q=[0 0.5 2]; b=interp1(x,v,q);"
                   " r=1/b(1)+1/b(3);", -math.inf)
        self.check("x=[0 1 2]; v=[-0 0 -0];"
                   " q=[0.5]; b=interp1(x,v,q);"
                   " r=1/b(1);", math.inf)
        # Extreme scale: the exact double formula,
        # t overflow included.
        self.check("x=[0 1]; v=[1e308 1e308]; q=[0.5];"
                   " b=interp1(x,v,q); r=b(1);", 1e308)
        self.check("x=[-1e308 1e308]; v=[0 10]; q=[0];"
                   " b=interp1(x,v,q); r=b(1);", 0.0)
        self.check("x=[0 1]; v=[1/0 -1/0]; q=[0.5];"
                   " b=interp1(x,v,q); r=b(1);")
        self.check("x=[0 5e-324]; v=[0 10];"
                   " q=[5e-324]; b=interp1(x,v,q);"
                   " r=b(1);", 10.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling linear/nearest/next/previous
        # x no-extrapolation/'extrap'/fill scalar/
        # fill array, the two-argument form and in
        # place; x shuffled by rotation or reversal,
        # v a row vector, a column or a matrix, xq a
        # small matrix with Inf/-Inf/NaN/-0/subnormal
        # injected into v and xq and exact knots
        # among the queries. Every result element is
        # folded into two modular hashes by exact
        # sign/exponent/significand code (as
        # test_aot_215); equal hashes and disp output
        # against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " n=1+mod(c,6); cols=1+mod(c*3,3);"
            " xs=zeros(1,n);"
            " for k=1:n"
            " xs(k)=-2+(k-1)*0.37+mod(c+k,3)*0.01; end"
            " vs=zeros(n,cols);"
            " for j=1:cols for k=1:n"
            " s=mod(s*48271,2147483647);"
            " w=mod(s,8)-4; if w>=0, w=w+1; end"
            " t=mod(s,89); e=mod(s,61)-30;"
            " val=w*2^e;"
            " if t==0, val=1/0; elseif t==1, val=-1/0;"
            " elseif t==2, val=0/0;"
            " elseif t==3, val=-(0/0);"
            " elseif t==4, val=-0;"
            " elseif t==5, val=5e-324;"
            " elseif t==6, val=0; end"
            " vs(k,j)=val; end end"
            " p=zeros(1,n);"
            " for k=1:n"
            " if mod(c,3)==0, p(k)=k;"
            " elseif mod(c,3)==1, p(k)=n+1-k;"
            " else p(k)=1+mod(k+mod(c,5),n); end end"
            " x=zeros(1,n);"
            " for k=1:n, x(k)=xs(p(k)); end"
            " if cols==1 && mod(c,2)==0"
            " v=zeros(1,n);"
            " for k=1:n, v(k)=vs(p(k),1); end"
            " else v=zeros(n,cols);"
            " for j=1:cols for k=1:n"
            " v(k,j)=vs(p(k),j); end end end"
            " qr=1+mod(c,3); qc=1+mod(c*7,4);"
            " q=zeros(qr,qc);"
            " for k=1:qr*qc"
            " s=mod(s*48271,2147483647);"
            " t=mod(s,97);"
            " qv=-2.5+mod(s,1000)/160;"
            " if t==0, qv=1/0; elseif t==1, qv=-1/0;"
            " elseif t==2, qv=0/0;"
            " elseif t==3, qv=-0;"
            " elseif t==4, qv=xs(1+mod(s,n));"
            " elseif t==5, qv=5e-324; end"
            " q(k)=qv; end"
            " f=mod(c,7)-3.5; fa=[f];"
            " d=mod(c,16);"
            " if d==0, b=interp1(x,v,q);"
            " elseif d==1, b=interp1(x,v,q,'nearest');"
            " elseif d==2, b=interp1(x,v,q,'next');"
            " elseif d==3, b=interp1(x,v,q,'previous');"
            " elseif d==4"
            " b=interp1(x,v,q,'linear','extrap');"
            " elseif d==5"
            " b=interp1(x,v,q,'nearest','extrap');"
            " elseif d==6, b=interp1(x,v,q,'linear',f);"
            " elseif d==7, b=interp1(x,v,q,'next',fa);"
            " elseif d==8, b=interp1(x,v,q,'extrap');"
            " elseif d==9, b=interp1(x,v,q,f);"
            " elseif d==10, q=interp1(x,v,q); b=q;"
            " elseif d==11"
            " if cols==1, vv=zeros(1,n);"
            " for k=1:n, vv(k)=vs(k,1); end"
            " else vv=vs; end"
            " qq=zeros(qr,qc);"
            " for k=1:qr*qc"
            " qq(k)=0.5+mod(k*37+c,40)/10; end"
            " b=interp1(vv,qq);"
            " elseif d==12"
            " b=interp1(x,v,q,'previous','extrap');"
            " elseif d==13"
            " b=interp1(x,v,q,'linear',fa);"
            " elseif d==14, v=interp1(x,v,q); b=v;"
            " else b=interp1(x,v,q,'linear'); end"
            " h1=mod(h1*1000003+size(b,1)*100+size(b,2),"
            "2147483647);"
            " h2=mod(h2*999983+size(b,1)*100+size(b,2),"
            "1000000007);"
            " for k=1:numel(b)"
            " val=b(k);"
            " if val~=val, code=4000001; sg=0; ex=0;"
            " elseif val==1/0, code=4000002; sg=0; ex=0;"
            " elseif val==-1/0, code=4000003; sg=0; ex=0;"
            " elseif val==0, code=4000004;"
            " sg=(1/val<0); ex=0;"
            " else sg=(val<0);"
            " ex=floor(log(abs(val))/log(2));"
            " mant=abs(val)/2^ex;"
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
        self.check("x=[0 1]; v=[0 1]; q=[0.5];"
                   " b=interp1(x,v,q,'spline'); r=b(1);",
                   0.5, path="interpreter")
        self.check("x=[0 1]; v=[0 1]; q=[0.5];"
                   " b=interp1(x,v,q,' LINEAR '); r=b(1);",
                   0.5, path="interpreter")
        self.check("b=interp1([0 1],[0 10],[0.5]);"
                   " r=b(1);", 5.0, path="interpreter")
        self.check("x=[0 1]; v=[0 10]; q=[0.5];"
                   " b=interp1(x,v,q+0); r=b(1);", 5.0,
                   path="interpreter")
        self.check("x=[0 1]; v=[0 10]; q=[2];"
                   " b=interp1(x,v,q,'linear',1+1);"
                   " r=b(1);", 2.0, path="interpreter")
        self.check("function y=interp1(a,b,c)\n"
                   " y=a+b+c;\nend\n"
                   "x=1; v=2; q=3; b=interp1(x,v,q);"
                   " r=b(1);", 6.0, path="interpreter")
        self.check("interp1=[10 20 30]; r=interp1(2);",
                   20.0)
        value, path = run_aot(
            "x=[0 1]; v=[0+1i 1]; q=[0.5];"
            " b=interp1(x,v,q); r=b(1);", "r")
        self.assertEqual(path, "interpreter")

    def test_errors_stand(self):
        for src in ("x=[0 1 1]; v=[0 1 2]; q=[0.5];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=[0 -0]; v=[0 1]; q=[0];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=[0 0/0 2]; v=[0 1 2]; q=[0.5];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=[0 1;2 3]; v=[0 1]; q=[0.5];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=zeros(0,3); v=zeros(0,1); q=[1];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=[0 1]; v=[0 1 2]; q=[0.5];"
                    " b=interp1(x,v,q); r=b(1);",
                    "x=[0 1]; v=zeros(2,0); q=[0.5];"
                    " b=interp1(x,v,q); r=b(1);",
                    "v=zeros(0,3); q=[1];"
                    " b=interp1(v,q); r=b(1);",
                    "v=zeros(3,0); q=[1];"
                    " b=interp1(v,q); r=b(1);",
                    "x=[0 1]; v=[0 10]; q=[2];"
                    " f=[1 2]; b=interp1(x,v,q,'linear',f);"
                    " r=b(1);",
                    "x=[0 1]; v=[0 10]; q=[2];"
                    " b=interp1(x,v,q,'extrap','linear');"
                    " r=b(1);",
                    "x=[0 1]; v=[0 10]; q=[2];"
                    " b=interp1(x,v,q,'linear','linear');"
                    " r=b(1);",
                    "x=[0 1]; v=[0 10]; q=[0.5];"
                    " b=interp1(x,v,q,'linear','extrap',1);"
                    " r=b(1);",
                    "b=interp1([0 1]); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("x=zeros(1,2000); v=zeros(1,2000);"
               " q=zeros(1,2000);"
               " for i=1:2000, x(i)=i*0.01;"
               " v(i)=0.9+mod(i*7919,500)/5000;"
               " q(i)=0.005+i*0.0099; end"
               " s=0; for k=1:30, v(1)=0.9+k/10000;"
               " b=interp1(x,v,q);"
               " s=s+b(2000)+b(1000); end r=s;")
        interp_value = float(run_source(src)
                             .env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-interp219-") as td:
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
        print(f"interp1 hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
