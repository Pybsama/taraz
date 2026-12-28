#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the mode reduction in the AOT
subset (step 291).

mode was uncompiled: `a=[3 1 3 1 2];
r=mode(a);` and its kin all fell back to the
interpreter, although median/std/var and the
other reductions compile since steps
147-155. Now mode(a) on a vector,
mode(a,'all'), the array assignments
b = mode(a,1) / mode(a,2), mode(a,dim) in a
scalar context only when the result is
1-by-1, and mode(x) / mode(x,dim) /
mode(x,'all') on a scalar compile, each with
an optional exact 'omitnan' / 'includenan'
flag in either position and mode(a,[]) as
the no-dimension form.

Semantics are the interpreter's _mode1,
probed before implementation and replicated
exactly: the smallest most-frequent value, a
frequency tie taking the smallest, NaN never
counted under either flag (mode([1 NaN NaN])
is 1, an all-NaN or empty slice is the
canonical NaN), -0 grouping with 0 and
returning +0, +/-Inf ordinary values.
Counting sorts a scratch copy with NaNs
dropped and zeros normalised; the source
array is never reordered. A matrix mode(a)
is a row vector and falls back, as do an
empty 0-by-c / r-by-0 no-dimension mode
(its collapsed shape stands), vecdim, dim 3,
a non-literal or doubled dimension,
case/space flag variants, an empty dimension
in the assignment form, the two/three-output
[m,f] / [m,f,c] forms, a matrix-literal or
expression operand, and complex or logical
input.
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
class TestAotMode291(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it (the sign of a NaN created
        # by 0/0 itself already differs between the
        # paths, pre-existing and not this step's;
        # mode's own NaN is canonical and pinned
        # below against math.nan).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None \
                    and math.isnan(expected):
                self.assertEqual(bits(value),
                                 bits(expected), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)

    def test_vector_all_and_dim_forms(self):
        # Smallest most-frequent; a tie takes the
        # smallest.
        self.check("a=[3 1 3 1 2]; r=mode(a);", 1.0)
        self.check("a=[3;1;3]; r=mode(a);", 3.0)
        self.check("a=[2 2 1 1]; r=mode(a);", 1.0)
        self.check("a=[5 4 3]; r=mode(a);", 3.0)
        self.check("a=[1 2;1 3]; r=mode(a,'all');", 1.0)
        self.check("a=[1 2;1 3]; b=mode(a,1);"
                   " r=b(1)*10+b(2)+size(b,1)*100"
                   "+size(b,2)*1000;", 2112.0)
        self.check("a=[1 2;1 3]; b=mode(a,2);"
                   " r=b(1)*10+b(2)+size(b,1)*100"
                   "+size(b,2)*1000;", 1211.0)
        # Flags in either position, either kind:
        # NaN is never counted under both.
        self.check("a=[1 2;1 3]; b=mode(a,'omitnan',1);"
                   " r=b(1)*10+b(2);", 12.0)
        self.check("a=[1 2;1 3];"
                   " b=mode(a,2,'includenan');"
                   " r=b(1)*10+b(2);", 11.0)
        self.check("a=[1 0/0 0/0 2 2];"
                   " r=mode(a,'includenan');", 2.0)
        self.check("a=[1 0/0 0/0]; r=mode(a,'omitnan');",
                   1.0)
        self.check("a=[1 1 2]; r=mode(a,[]);", 1.0)
        # Scalar context with a dimension compiles
        # only at a 1-by-1 result (a bare
        # r=mode(a,dim) is the array assignment
        # above, as median has it).
        self.check("a=[2;2;1]; r=mode(a,1)+0;", 2.0)
        self.check("a=[2 2 1]; r=mode(a,2)+0;", 2.0)
        self.check("a=[1 2;1 3]; r=mode(a,1)+0;", 1.0,
                   path="interpreter")
        # The result feeds other compiled forms;
        # the source is never reordered.
        self.check("a=[3 1 3]; r=mode(a)+a(1)*10+a(2);",
                   34.0)
        self.check("a=[3 1 3 1]; b=mode(a,2);"
                   " r=sum(sum(b))+numel(b);", 2.0)
        # disp of the array result.
        src = "a=[1 2;1 3]; b=mode(a,1);" \
              " disp(b); r=b(1);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(1.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        self.check("x=5; r=mode(x);", 5.0)
        self.check("x=5; r=mode(x,1);", 5.0)
        self.check("x=5; r=mode(x,2,'omitnan');", 5.0)
        self.check("x=5; r=mode(x,'all');", 5.0)
        self.check("x=5; r=mode(x,[]);", 5.0)
        # -0 groups with 0 and returns +0; NaN is
        # the canonical NaN.
        self.check("x=-0; r=1/mode(x);", math.inf)
        self.check("x=0/0; r=mode(x);", math.nan)
        self.check("x=1/0; r=mode(x);", math.inf)

    def test_nan_inf_signed_zero(self):
        # NaN never counts, however many; all-NaN
        # is the canonical NaN, bit for bit.
        self.check("a=[0/0 0/0 7]; r=mode(a);", 7.0)
        self.check("a=[0/0 0/0]; r=mode(a);", math.nan)
        self.check("a=[-(0/0) -(0/0)]; r=mode(a);",
                   math.nan)
        self.check("a=[1 0/0;0/0 0/0];"
                   " r=mode(a,'all');", 1.0)
        # -0 and +0 are one group returning +0,
        # whichever sign the slice holds.
        self.check("a=[-0 0 1]; r=1/mode(a);", math.inf)
        self.check("a=[-0 -0 1]; r=1/mode(a);",
                   math.inf)
        self.check("a=[0 0 -1]; r=1/mode(a);", math.inf)
        self.check("a=[-1 -0 -0]; r=mode(a);", 0.0)
        # Inf duplicates merge; a tie between the
        # infinities takes -Inf, the smallest.
        self.check("a=[1/0 1/0 1]; r=mode(a);", math.inf)
        self.check("a=[-1/0 -1/0 1/0 1/0]; r=mode(a);",
                   -math.inf)
        self.check("a=[5e-324 5e-324 0]; r=mode(a);",
                   5e-324)
        self.check("a=[1e308 1e308 -1e308]; r=mode(a);",
                   1e308)

    def test_empty_shapes(self):
        # 0-by-0 / 0-by-1 / 1-by-0 no-dimension and
        # every 'all' empty are the scalar NaN.
        self.check("a=zeros(0,0); r=mode(a);", math.nan)
        self.check("a=zeros(0,1); r=mode(a);", math.nan)
        self.check("a=zeros(1,0); r=mode(a);", math.nan)
        self.check("a=zeros(0,3); r=mode(a,'all');",
                   math.nan)
        self.check("a=zeros(3,0); r=mode(a,'all');",
                   math.nan)
        # The collapsed empty shapes and the empty
        # dimension assignment stay with the
        # interpreter, shapes included.
        self.check("a=zeros(0,3); b=mode(a);"
                   " r=size(b,1)*10+size(b,2);", 13.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=mode(a);"
                   " r=size(b,1)*10+size(b,2);", 10.0,
                   path="interpreter")
        self.check("a=zeros(0,3); b=mode(a,1);"
                   " r=size(b,1)*10+size(b,2);", 13.0,
                   path="interpreter")
        self.check("a=zeros(3,0); b=mode(a,2);"
                   " r=size(b,1)*10+size(b,2);", 31.0,
                   path="interpreter")
        # A matrix mode(a) is a row vector.
        self.check("a=[1 2;1 3]; b=mode(a);"
                   " r=b(1)*10+b(2);", 12.0,
                   path="interpreter")

    def test_in_place_and_reassignment(self):
        self.check("a=[1 2;1 3]; a=mode(a,1);"
                   " r=a(1)*10+a(2)+numel(a);", 14.0)
        self.check("a=[1 2;1 3]; a=mode(a,2);"
                   " r=a(1)*10+a(2)+numel(a);", 13.0)
        # Reassignment in a hot loop, shapes moving.
        self.check("a=[5 3 5 1;3 5 1 5]; s=0;"
                   " for k=1:50, b=mode(a,1);"
                   " s=s+b(1)+numel(b);"
                   " b=mode(a,2); s=s+b(2);"
                   " s=s+mode(a,'all'); end r=s;",
                   850.0)
        # A scalar target retyped stays with the
        # interpreter, as median has it.
        self.check("x=5; a=[1 2;1 3]; x=mode(a,1);"
                   " r=x(2);", 2.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 3000 seeded cases in one compiled
        # program: shapes cycle through
        # row/column/matrix extents, the form
        # cycles eight spellings (dim 1/2 with and
        # without flags in either position, 'all',
        # flag+'all', a scalar element, and a
        # scalar-context dimension). Values are
        # v*2^e with v in -3..3, so duplicates and
        # ties abound; Inf/-Inf/NaN/-(NaN)/-0/0
        # injected. The shape and every element of
        # the result are folded into two modular
        # hashes by an exact code: sign, exponent
        # and the 53-bit significand extracted by
        # exact power-of-two scaling, so a
        # one-position or one-bit difference
        # anywhere in the 3000 results changes the
        # hash. Equal hashes and equal disp output
        # against the interpreter. (The NaN code
        # is sign-blind; mode's canonical NaN is
        # pinned bitwise above.)
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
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
            " for k=1:numel(a)"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,7)-3; t=mod(s,89);"
            " e=mod(s,5)-2;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0; end"
            " a(k)=x; end")
        src = (
            "s=987654321; h1=0; h2=0;"
            " code=0; sg=0; ex=0; mant=0; x=0; mm=0;"
            " for c=1:3000"
            " nr=1+mod(c,4); nc=1+mod(c*7,5);"
            " a=zeros(nr,nc);"
            + fill +
            " d=mod(c,8);"
            " if d==0, b=mode(a,1);"
            " elseif d==1, b=mode(a,2);"
            " elseif d==2, b=mode(a,'omitnan',1);"
            " elseif d==3, b=mode(a,2,'includenan');"
            " elseif d==4, mm=mode(a,'all');"
            " b=zeros(1,1); b(1)=mm;"
            " elseif d==5, mm=mode(a,'omitnan','all');"
            " b=zeros(1,1); b(1)=mm;"
            " elseif d==6, mm=mode(a(1));"
            " b=zeros(1,1); b(1)=mm;"
            " elseif nc==1, b=zeros(1,1);"
            " b(1)=mode(a,1);"
            " else mm=mode(a,'all');"
            " b=zeros(1,1); b(1)=mm; end"
            + fold("b")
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

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named mode is the local
        # function, in both paths; an array named
        # mode is indexing.
        self.check("r=mode(3);\n"
                   "function y=mode(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("mode=[7 8]; r=mode(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 1 x]; y=mode(a);\nend\n", 3.0)

    def test_fallbacks_stay_with_interpreter(self):
        # The frequency and cell outputs stay with
        # the interpreter.
        self.check("a=[1 1 2]; [m,f]=mode(a);"
                   " r=m*10+f;", 12.0,
                   path="interpreter")
        self.check("a=[1 2;1 3]; [m,f]=mode(a,1);"
                   " r=m(2)*10+f(1);", 22.0,
                   path="interpreter")
        # dim 3 is an identity copy there; vecdim
        # reduces both dimensions.
        self.check("a=[1 1 2]; b=mode(a,3);"
                   " r=b(3)*10+numel(b);", 23.0,
                   path="interpreter")
        self.check("a=[1 2;1 3]; r=mode(a,[1 2]);", 1.0,
                   path="interpreter")
        # The interpreter's overwrite spellings
        # (a later 'all' or flag wins there) stay
        # with it.
        self.check("a=[1 2;1 3]; r=mode(a,1,'all');",
                   1.0, path="interpreter")
        self.check("a=[1 1 2];"
                   " r=mode(a,'omitnan','omitnan');",
                   1.0, path="interpreter")
        # Case/space flag variants the interpreter
        # normalises itself.
        self.check("a=[1 1 2]; r=mode(a,'ALL');", 1.0,
                   path="interpreter")
        self.check("a=[1 1 2]; r=mode(a,' omitnan ');",
                   1.0, path="interpreter")
        # A matrix-literal, nested or expression
        # operand is not a data operand.
        self.check("r=mode([1 1 2]);", 1.0,
                   path="interpreter")
        self.check("a=[1 1 2]; r=mode(sort(a));", 1.0,
                   path="interpreter")
        self.check("a=[1 1 2]; r=mode(a+1);", 2.0,
                   path="interpreter")
        # Complex and logical data never enter the
        # real subset.
        value, path = run_aot(
            "a=[1+2i 1+2i 3]; r=real(mode(a));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 1.0)
        self.check("a=[true true false]; r=mode(a);",
                   1.0, path="interpreter")

    def test_errors_stand(self):
        # A wrong argument count, an unknown or
        # doubled flag/dimension, a bad dimension,
        # and an undefined operand are interpreter
        # errors; the compiled path must fall back
        # and reproduce them, never answer silently.
        for src in ("r=mode();",
                    "a=[1 1 2]; r=mode(a,'bogus');",
                    "a=[1 1 2]; r=mode(a,1,2);",
                    "a=[1 1 2]; r=mode(a,'all',1);",
                    "a=[1 1 2]; r=mode(a,0);",
                    "a=[1 1 2]; r=mode(a,-1);",
                    "a=[1 1 2]; r=mode(a,1.5);",
                    "r=mode(y);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 291 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("a=zeros(20,30);"
               " for i=1:600,"
               " a(i)=mod(i*7919,50)/10;"
               " end"
               " s=0; for k=1:200, a(1)=k/100;"
               " b=mode(a,1); s=s+b(1)+b(30);"
               " b=mode(a,2); s=s+b(1)+b(20);"
               " s=s+mode(a,'all');"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-mode291-") as td:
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
        print(f"mode hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
