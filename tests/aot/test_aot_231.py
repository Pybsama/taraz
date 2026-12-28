#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for filter in the AOT subset
(Plan-2 step 231).

Before this step `b=[1 2]; a=[2 -1]; x=[1 2 3];
y=filter(b,a,x);` fell back to the interpreter:
conv compiled in step 227, polyval in step 223,
but the 1-D filter did not. Now
y = filter(b, a, x), y = filter(b, a, x, zi),
y = filter(b, a, x, []) and the two-output
[y, zf] = filter(...) compile ('~' discarding an
output); b, a, x and zi are array variables, or
scalar variables / numeric literals as 1-by-1
values.

Semantics are the interpreter's _filter_builtin,
probed before implementation and replicated
exactly in double operations: b and a nonempty
coefficient vectors, row or column, a(1) nonzero;
filtering along the first non-singleton dimension
of x -- down the columns of a matrix, along a row
vector, an empty x along dimension 1 -- with y
keeping x's shape exactly, empty included.
Direct-form II transposed as MATLAB documents:
b and a normalised by a(1) and zero-padded to
order = max(length(b), length(a)) - 1, then
y = b(1)*x + state(1) and state(i) = b(i+1)*x -
a(i+1)*y + state(i+1), the last state term +0 and
the order-0 state term +0, so a lone -0 output is
+0. zi seeds the state: empty for zero state,
else order values for one channel in any shape
(read row-major, as the interpreter reshapes it)
or one column per channel; zf is the final state,
order-by-channels. In place (a target also b, a,
x or zi, or named twice) computes aside and swaps
in output order; filter in a scalar context
compiles only for a 1-by-1 x. The dim argument, a
matrix-literal (other than [] for zi), nested,
string or expression data argument, a third
output, and complex input stay with the
interpreter, as do at run time an empty or matrix
b/a, a(1) zero and a mis-shaped zi, its errors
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
class TestAotFilter231(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_plain_forms(self):
        self.check("b=[1 2]; a=[2 -1]; x=[1 2 3];"
                   " y=filter(b,a,x);"
                   " r=y(1)*100+y(2)*10+y(3);", 77.125)
        # Column x, column coefficients: same values,
        # shape kept.
        self.check("b=[1;2]; a=[2;-1]; x=[1;2;3];"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*1000+size(y,2)*100+y(3);",
                   3104.625)
        # b longer than a, and a longer than b.
        self.check("b=[1 2 3]; a=[1]; x=[1 0 0 0];"
                   " y=filter(b,a,x);"
                   " r=y(2)*10+y(3)+y(4);", 23.0)
        self.check("b=[1]; a=[1 -0.5]; x=[1 0 0 0];"
                   " y=filter(b,a,x); r=y(4)*8;", 1.0)
        # Scalar b / a as variable and as literal.
        self.check("b=2; a=[4]; x=[1 2;3 4];"
                   " y=filter(b,a,x); r=y(2,1);", 1.5)
        self.check("b=[1 2]; a=1; x=[1 2 3];"
                   " y=filter(b,a,x); r=y(3);", 7.0)
        self.check("x=[1 2]; y=filter(3,2,x); r=y(2);",
                   3.0)
        self.check("b=[1 2]; x=[1 2]; y=filter(b,-2,x);"
                   " r=y(2);", -2.0)
        # In place: target is x, then b.
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " x=filter(b,a,x); r=x(2);", 4.0)
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " b=filter(b,a,x); r=b(2);", 4.0)

    def test_matrix_and_empty_shapes(self):
        # A matrix filters down its columns.
        self.check("b=[1 2]; a=[1]; x=[1 2;3 4];"
                   " y=filter(b,a,x);"
                   " r=y(2,1)*10+y(2,2);", 58.0)
        self.check("b=[1]; a=[1 -1]; x=[1 10;1 10;1 10];"
                   " y=filter(b,a,x);"
                   " r=y(3,1)*100+y(3,2);", 330.0)
        # Empty x keeps its shape exactly, every way.
        self.check("b=[1 2]; a=[1]; x=zeros(0,3);"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*10+size(y,2);", 3.0)
        self.check("b=[1 2]; a=[1]; x=zeros(3,0);"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*10+size(y,2);", 30.0)
        self.check("b=[1 2]; a=[1]; x=zeros(0,0);"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*10+size(y,2);", 0.0)
        self.check("b=[1 2]; a=[1]; x=zeros(1,0);"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*10+size(y,2);", 10.0)
        self.check("b=[1 2]; a=[1]; x=zeros(0,1);"
                   " y=filter(b,a,x);"
                   " r=size(y,1)*10+size(y,2);", 1.0)

    def test_zi_and_zf(self):
        self.check("b=[1]; a=[1 -0.5]; x=[1 0 0];"
                   " zi=[10]; [y,zf]=filter(b,a,x,zi);"
                   " r=y(1)*100+y(2)*10+zf(1);", 1156.375)
        # Chunked filtering: zf of the first chunk is
        # zi of the second, the whole signal's answer.
        self.check("b=[1 2]; a=[1 -0.5]; x1=[1 2];"
                   " x2=[3 4]; [y1,zf]=filter(b,a,x1);"
                   " y2=filter(b,a,x2,zf);"
                   " x=[1 2 3 4]; y=filter(b,a,x);"
                   " r=y2(2)-y(4);", 0.0)
        # One channel: zi in any shape, read row-major.
        self.check("b=[1 2 3]; a=[1]; x=[1;0];"
                   " zi=[10 20]; [y,zf]=filter(b,a,x,zi);"
                   " r=y(2)*10+zf(1);", 223.0)
        self.check("b=[1 2 3 4 5]; a=[1]; x=[1];"
                   " zi=[10 20;30 40];"
                   " [y,zf]=filter(b,a,x,zi);"
                   " r=y(1)*1000+zf(2)*100+zf(3)*10+zf(4);",
                   14745.0)
        # A matrix: one zi column per channel, zf the
        # same shape.
        self.check("b=[1 2]; a=[1 -0.5 0.25];"
                   " x=[1 2;3 4;5 6]; zi=[10 20;30 40];"
                   " [y,zf]=filter(b,a,x,zi);"
                   " r=y(3,2)*1000+size(zf,1)*100"
                   "+size(zf,2)*10+zf(2,2);", 38210.5)
        # Empty zi (literal and variable) is zero state;
        # order 0 has a 0-by-channels zf.
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " y=filter(b,a,x,[]); r=y(2);", 4.0)
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " zi=zeros(0,3); y=filter(b,a,x,zi);"
                   " r=y(2);", 4.0)
        self.check("b=[1]; a=[1]; x=[1 2];"
                   " [y,zf]=filter(b,a,x);"
                   " r=size(zf,1)*10+size(zf,2)+y(2);", 3.0)
        self.check("b=[1 2]; a=[1]; x=zeros(0,3);"
                   " zi=[9 9 9]; [y,zf]=filter(b,a,x,zi);"
                   " r=size(zf,1)*10+size(zf,2)+zf(3);",
                   22.0)
        # Discarded outputs, a repeated target keeping
        # the second output, in place through zi.
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " [~,zf]=filter(b,a,x); r=zf(1);", 4.0)
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " [y,~]=filter(b,a,x); r=y(2);", 4.0)
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " [y,y]=filter(b,a,x);"
                   " r=y(1)+size(y,2);", 5.0)
        self.check("b=[1 2]; a=[1]; x=[1 2]; zi=[9];"
                   " [y,zi]=filter(b,a,x,zi);"
                   " r=y(1)*10+zi(1);", 104.0)

    def test_scalar_context(self):
        self.check("r=filter(2,4,6)+0;", 3.0)
        self.check("b=[1 2]; a=[1]; x=5; zi=9;"
                   " r=filter(b,a,x,zi)+0;", 14.0)
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " r=filter(b,a,x)+0;", 1.0,
                   path="interpreter")

    def test_nan_inf_and_signed_zero(self):
        # The +0 state term: a lone -0 output is +0.
        self.check("b=[-0]; a=[1]; x=[1];"
                   " y=filter(b,a,x); r=1/y(1);", math.inf)
        self.check("b=[1]; a=[1]; x=[-0];"
                   " y=filter(b,a,x); r=1/y(1);", math.inf)
        self.check("b=[0]; a=[1 -1]; x=[1 1]; zi=[-0];"
                   " y=filter(b,a,x,zi); r=1/y(1);",
                   math.inf)
        # a(1) Inf normalises every coefficient to 0
        # (and a(1)/a(1) to NaN, never read); a(1) NaN
        # poisons the output, as the interpreter has it.
        self.check("b=[1 2]; a=[1/0 1]; x=[1 2];"
                   " y=filter(b,a,x); r=y(1)+y(2);", 0.0)
        value, path = run_aot(
            "b=[1 2]; a=[0/0 1]; x=[1 2];"
            " y=filter(b,a,x); r=y(1);", "r")
        self.assertEqual(path, "compiled")
        self.assertTrue(math.isnan(value))
        self.check("b=[1/0]; a=[1]; x=[0 1];"
                   " y=filter(b,a,x); r=y(1);")
        self.check("b=[1 1]; a=[1 -1]; x=[1/0 1];"
                   " y=filter(b,a,x); r=y(2);")
        # (The sign of a NaN input itself already
        # differs between compiled code and
        # interpreter, pre-existing as step 223
        # records; the result is NaN either way, and
        # the seeded batch folds NaN by class, not
        # sign.)
        value, path = run_aot(
            "b=[1]; a=[1]; x=[0/0]; y=filter(b,a,x);"
            " r=y(1);", "r")
        self.assertEqual(path, "compiled")
        self.assertTrue(math.isnan(value))
        # Extreme scale: overflow and subnormal
        # coefficients, the exact double recurrence.
        self.check("b=[1e308 1e308]; a=[1]; x=[1 1];"
                   " y=filter(b,a,x); r=y(2);", math.inf)
        self.check("b=[5e-324]; a=[1]; x=[1];"
                   " y=filter(b,a,x); r=y(1);", 5e-324)
        self.check("b=[1e200]; a=[1e-200 -1]; x=[1 1];"
                   " y=filter(b,a,x); r=y(2);")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # forms cycling plain / [y,zf] / zi matrix /
        # zi transposed (the flat one-channel shape) /
        # in-place x / scalar b / scalar a / [] zi /
        # [y,~] with zi / [~,zf] with zi; coefficient
        # lengths 1..5 in either orientation, x a row,
        # a column, a matrix, 0-by-N, M-by-0 or 1-by-1,
        # so every channel count and empty shape runs.
        # Inf/-Inf/NaN/-NaN/-0/subnormal injected into
        # b, a, x and zi (a(1) repaired only when
        # exactly zero, its error being the
        # interpreter's), coefficients to 2^60. Every
        # y and zf element is folded into two modular
        # hashes by exact sign/exponent/significand
        # code (as test_aot_227); equal hashes and disp
        # output against the interpreter.
        fill = (
            " for k=1:numel({v})"
            " s=mod(s*48271,2147483647);"
            " w=mod(s,8)-4; if w>=0, w=w+1; end"
            " t=mod(s,{m}); e=mod(s,{e})-{h};"
            " val=w*2^e;"
            " if t==0, val=1/0; elseif t==1, val=-1/0;"
            " elseif t==2, val=0/0;"
            " elseif t==3, val=-(0/0);"
            " elseif t==4, val=-0;"
            " elseif t==5, val=5e-324;"
            " elseif t==6, val=0; end"
            " {v}(k)=val; end")
        fold = (
            " h1=mod(h1*1000003+size({v},1)*100+size({v},2),"
            "2147483647);"
            " h2=mod(h2*999983+size({v},1)*100+size({v},2),"
            "1000000007);"
            " for k=1:numel({v})"
            " val={v}(k);"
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
            " end")
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nb=mod(c,5)+1; na=mod(c*3,5)+1;"
            " order=max(nb,na)-1;"
            " if mod(c,2)==0, b=zeros(1,nb);"
            " else b=zeros(nb,1); end"
            " if mod(c,3)==0, a=zeros(na,1);"
            " else a=zeros(1,na); end"
            " L=mod(c*7,9); M=mod(c*5,4)+2;"
            " N=mod(c*3,4)+2; sh=mod(c,6);"
            " if sh==0, x=zeros(1,L); rest=1;"
            " if L==0, rest=0; end"
            " elseif sh==1, x=zeros(L,1); rest=1;"
            " elseif sh==2, x=zeros(M,N); rest=N;"
            " elseif sh==3, x=zeros(0,N); rest=N;"
            " elseif sh==4, x=zeros(M,0); rest=0;"
            " else x=zeros(1,1); rest=1; end"
            + fill.format(v="b", m=89, e=121, h=60)
            + fill.format(v="a", m=97, e=121, h=60)
            + fill.format(v="x", m=83, e=61, h=30)
            + " if a(1)==0, a(1)=2; end"
            " zi=zeros(order,rest);"
            + fill.format(v="zi", m=79, e=61, h=30)
            + " ps=mod(c,9)-4.5;"
            " y=zeros(0,0); zf=zeros(0,0);"
            " d=mod(c,10);"
            " if d==0, y=filter(b,a,x);"
            " elseif d==1, [y,zf]=filter(b,a,x);"
            " elseif d==2, [y,zf]=filter(b,a,x,zi);"
            " elseif d==3, if rest==1, zi2=zi';"
            " else zi2=zi; end"
            " [y,zf]=filter(b,a,x,zi2);"
            " elseif d==4, x=filter(b,a,x); y=x;"
            " elseif d==5, y=filter(ps,a,x);"
            " elseif d==6, y=filter(b,ps,x);"
            " elseif d==7, y=filter(b,a,x,[]);"
            " elseif d==8, [y,~]=filter(b,a,x,zi);"
            " else [~,zf]=filter(b,a,x,zi); end"
            + fold.format(v="y")
            + fold.format(v="zf")
            + " end"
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
        self.check("y=filter([1 2],[1],[1 2]); r=y(1);",
                   1.0, path="interpreter")
        self.check("b=[1 2]; a=[1]; x=[1 2];"
                   " y=filter(b+0,a,x); r=y(1);", 1.0,
                   path="interpreter")
        # The dim argument is the interpreter's.
        self.check("b=[1 2]; a=[1]; x=[1 2;3 4];"
                   " y=filter(b,a,x,[],2); r=y(2,2);", 10.0,
                   path="interpreter")
        self.check("function y=filter(p,q,w)\n"
                   " y=p+q+w;\nend\n"
                   "u=1; v=2; w=3; b=filter(u,v,w);"
                   " r=b(1);", 6.0, path="interpreter")
        self.check("filter=[10 20 30]; r=filter(2);",
                   20.0)
        value, path = run_aot(
            "b=[1+1i]; a=[1]; x=[1 2];"
            " y=filter(b,a,x); r=real(y(1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(bits(value), bits(1.0))

    def test_errors_stand(self):
        for src in ("b=[1 2;3 4]; a=[1]; x=[1];"
                    " y=filter(b,a,x); r=y(1);",
                    "b=[1]; a=[1 2;3 4]; x=[1];"
                    " y=filter(b,a,x); r=y(1);",
                    "b=zeros(0,0); a=[1]; x=[1];"
                    " y=filter(b,a,x); r=y(1);",
                    "b=[1]; a=[0]; x=[1];"
                    " y=filter(b,a,x); r=y(1);",
                    "b=[1]; a=[-0]; x=[1];"
                    " y=filter(b,a,x); r=y(1);",
                    "b=[1 2]; a=[1]; x=[1 2;3 4]; zi=[9];"
                    " y=filter(b,a,x,zi); r=y(1);",
                    "b=[1]; a=[1]; x=[1 2]; zi=[9];"
                    " y=filter(b,a,x,zi); r=y(1);",
                    "b=[1]; a=[1]; y=filter(b,a); r=1;",
                    "y=filter(); r=1;",
                    "b=[1]; a=[1]; x=[1];"
                    " y=filter(b,a,x,[],1,9); r=y(1);",
                    "b=[1 2]; a=[1]; x=[1 2];"
                    " [y,zf,w]=filter(b,a,x); r=y(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing; before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("b=zeros(1,9); a=zeros(1,9);"
               " x=zeros(10000,1);"
               " for i=1:9, b(i)=mod(i*37,11)/10-0.5;"
               " a(i)=mod(i*13,7)/10-0.3; end"
               " a(1)=1;"
               " for i=1:10000, x(i)=mod(i*29,13)/10-0.6;"
               " end"
               " s=0; for k=1:10, b(1)=0.01+k/10000;"
               " y=filter(b,a,x);"
               " s=s+y(10000)+y(5000); end r=s;")
        interp_value = float(run_source(src)
                             .env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-filter231-") as td:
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
        print(f"filter hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
