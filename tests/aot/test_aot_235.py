#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for rms/rssq/peak2peak/peak2rms in the AOT
subset (Plan-2 step 235).

cummin already compiled (step 183, closing the flag
left in step 179), so this step takes the next
uncompiled simple reductions: before it
`a=[3 4]; b=rms(a); r=b(1);` and its rssq/peak2peak/
peak2rms kin all fell back to the interpreter. Now
b = name(a[, dim]['all']['omitnan'/'includenan'])
with a literal dim 1 or 2 and exact flags in any
order after the array (a later dim/'all' or nan
flag overwriting an earlier one of its kind, at
most three arguments), and b = name(x[, ...]) on a
scalar, compile; name(a, ...) in a scalar context
compiles only when the result is 1-by-1.

Semantics are the interpreter's _measure_reduce,
probed before implementation and replicated
exactly: the operating dimension (default the
first non-singleton) reduces to 1, 'all' to 1-by-1;
the squares are plain double products with no
scaling, so rms([1e308 1e308]) is Inf and
rms([1e-200 1e-200]) is +0, summed in NumPy's own
order per axis -- pairwise over a row slice, a lone
column and the row-major 'all' ravel, sequential
down the columns of a matrix. NaN is included by
default (rms/rssq/peak2rms then the canonical
positive NaN), 'omitnan' drops it (an all-NaN slice
is NaN, rssq +0); an empty rms is NaN in the
collapsed shape (0-by-0 default/'all' 1-by-1), an
empty rssq +0, and an empty peak slice is the
interpreter's reduction error. vecdim, dim >= 3,
case/space flag variants, a non-literal, zero,
negative or fractional dimension, a matrix-literal
argument, a fourth argument, a peak2peak slice
longer than 1 holding a NaN under 'includenan'
(NumPy's NaN sign there is position-dependent),
and complex input stay with the interpreter.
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
class TestAotMeasure235(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the squares, their
        # summation order, the division and the square
        # root are the interpreter's exact double
        # operations in both paths. One exception,
        # pre-existing and not this step's: a NaN
        # created by 0/0 is negative in compiled code
        # and positive in the interpreter, so a NaN
        # result checks as NaN unless expected is a
        # NaN, whose sign must then match bitwise --
        # the canonical-NaN and generated-NaN cases.
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None and math.isnan(expected):
                self.assertEqual(bits(value), bits(expected),
                                 src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_vector_and_matrix_forms(self):
        # Row vector: default dimension is 2.
        self.check("a=[3 4]; b=rssq(a); r=b(1);", 5.0)
        self.check("a=[3 4]; b=peak2peak(a); r=b(1);", 1.0)
        self.check("a=[3;4]; b=rssq(a); r=b(1);", 5.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[3 4;0 0]; b=rssq(a);"
                   " r=b(1)*10+b(2);", 34.0)
        self.check("a=[3 4;0 0]; b=rssq(a,1);"
                   " r=b(1)*10+b(2);", 34.0)
        self.check("a=[3 4;0 0]; b=rssq(a,2);"
                   " r=b(1)*10+b(2);", 50.0)
        self.check("a=[3 4;0 0]; b=peak2peak(a);"
                   " r=b(1)*10+b(2);", 34.0)
        self.check("a=[3 4;0 0]; b=peak2peak(a,2);"
                   " r=b(1)*10+b(2);", 10.0)
        self.check("a=[3 4;0 0]; b=rms(a,'all'); r=b(1);",
                   2.5)
        self.check("a=[3 4;0 0]; b=peak2rms(a,'all');"
                   " r=b(1);", 1.6)
        # A later dim/'all' overwrites an earlier one,
        # as the interpreter's argument loop has it.
        self.check("a=[3 4;0 0]; b=rssq(a,1,2); r=b(1);",
                   5.0)
        self.check("a=[3 4;0 0]; b=rssq(a,2,1); r=b(2);",
                   4.0)
        self.check("a=[3 4;0 0]; b=rssq(a,'all',1);"
                   " r=b(2);", 4.0)
        self.check("a=[3 4;0 0]; b=rssq(a,1,'all');"
                   " r=b(1);", 5.0)
        # Flags before the dimension, and a later nan
        # flag overwriting an earlier one.
        self.check("a=[3 0/0;0 0]; b=rssq(a,'omitnan',1);"
                   " r=b(1);", 3.0)
        self.check("a=[3 0/0];"
                   " b=rssq(a,'omitnan','includenan');"
                   " r=b(1);", math.nan)
        self.check("a=[3 0/0];"
                   " b=rssq(a,'includenan','omitnan');"
                   " r=b(1);", 3.0)
        # The source array is never modified.
        self.check("a=[3 4]; b=rssq(a); r=b(1)*10+a(2);",
                   54.0)
        # In place, both dimensions and 'all'.
        self.check("a=[3 4;0 0]; a=rssq(a,1);"
                   " r=a(1)*10+a(2);", 34.0)
        self.check("a=[3 4;0 0]; a=rssq(a,2);"
                   " r=a(1)*10+a(2);", 50.0)
        self.check("a=[3 4;0 0]; a=rms(a,'all'); r=a(1);",
                   2.5)
        self.check("a=[3 4]; a=peak2peak(a); r=a(1);", 1.0)
        # Reassignment in a hot loop.
        self.check("a=[3 4;0 0]; s=0;"
                   " for k=1:50, b=rssq(a,2); s=s+b(1); end"
                   " r=s;", 250.0)
        # disp of the array result.
        src = "a=[3 4;0 0]; b=rssq(a,1); disp(b); r=b(2);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(4.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        # Scalar context on an array: only a 1-by-1
        # result compiles (a bare r=rms(a) is the array
        # assignment form, as with sort).
        self.check("a=[5]; r=rms(a)+0;", 5.0)
        self.check("a=[3 4]; r=rssq(a,'all')+0;", 5.0)
        self.check("a=[3 4;0 0]; r=peak2peak(a,'all')+0;",
                   4.0)
        self.check("a=[-5]; r=peak2rms(a)+0;", 1.0)
        # Scalar source: the one-element slice. rms(x)
        # is the square root of its square, not |x|:
        # a huge x overflows, a tiny one underflows.
        self.check("x=-5; b=rms(x); r=b(1);", 5.0)
        self.check("x=-5; b=rssq(x,2,'omitnan'); r=b(1);",
                   5.0)
        self.check("x=-5; b=peak2peak(x); r=b(1);", 0.0)
        self.check("x=-5; b=peak2rms(x); r=b(1);", 1.0)
        self.check("x=1e308; b=rms(x); r=b(1);", math.inf)
        self.check("x=1e308; b=rssq(x); r=b(1);", math.inf)
        self.check("x=1e-200; b=rms(x); r=b(1);", 0.0)
        self.check("x=1e-200; b=peak2rms(x); r=b(1);",
                   math.inf)
        self.check("x=-0; b=rms(x); r=1/b(1);", math.inf)
        self.check("x=0; b=peak2rms(x); r=b(1);", -math.nan)
        self.check("x=1/0; b=peak2peak(x); r=b(1);",
                   -math.nan)
        self.check("x=1/0; b=peak2rms(x); r=b(1);",
                   -math.nan)
        # A NaN scalar: canonical positive, except
        # rssq 'omitnan' (+0) and peak2peak included,
        # which keeps the operand's own sign (pinned
        # relative to the seed below).
        self.check("x=-(0/0); b=rms(x); r=b(1);", math.nan)
        self.check("x=-(0/0); b=rssq(x,'omitnan'); r=b(1);",
                   0.0)
        self.check("x=-(0/0); b=peak2peak(x,'omitnan');"
                   " r=b(1);", math.nan)
        self.check("x=-(0/0); b=peak2rms(x,'omitnan');"
                   " r=b(1);", math.nan)
        for seed, done in (
                ("x=-(0/0); r=x;",
                 "x=-(0/0); b=peak2peak(x); r=b(1);"),
                ("a=[-(0/0)]; r=a(1);",
                 "a=[-(0/0)]; b=peak2peak(a); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)

    def test_nan_inf_signed_zero(self):
        # Included NaN: canonical positive for
        # rms/rssq/peak2rms, whatever its own sign.
        self.check("a=[3 -(0/0)]; b=rms(a); r=b(1);",
                   math.nan)
        self.check("a=[3 -(0/0)]; b=rssq(a); r=b(1);",
                   math.nan)
        self.check("a=[-(0/0) 3]; b=peak2rms(a); r=b(1);",
                   math.nan)
        # Omitnan drops it, leading or trailing.
        self.check("a=[0/0 3 4]; b=rssq(a,'omitnan');"
                   " r=b(1);", 5.0)
        self.check("a=[3 4 0/0]; b=peak2peak(a,'omitnan');"
                   " r=b(1);", 1.0)
        self.check("a=[0/0 -1 5];"
                   " b=peak2peak(a,'omitnan'); r=b(1);", 6.0)
        self.check("a=[0/0 3]; b=peak2rms(a,'omitnan');"
                   " r=b(1);", 1.0)
        # An all-NaN omitted slice.
        self.check("a=[0/0 0/0]; b=rms(a,'omitnan');"
                   " r=b(1);", math.nan)
        self.check("a=[0/0 0/0]; b=rssq(a,'omitnan');"
                   " r=b(1);", 0.0)
        self.check("a=[0/0 0/0];"
                   " b=peak2peak(a,'omitnan'); r=b(1);",
                   math.nan)
        self.check("a=[0/0 0/0];"
                   " b=peak2rms(a,'omitnan'); r=b(1);",
                   math.nan)
        # Inf: squares overflow to Inf, peak2rms is
        # Inf/Inf, peak2peak of one sign is Inf-Inf --
        # the generated negative NaN in both paths.
        self.check("a=[1/0 1]; b=rms(a); r=b(1);", math.inf)
        self.check("a=[-1/0 1/0]; b=peak2peak(a); r=b(1);",
                   math.inf)
        self.check("a=[1/0 1/0]; b=peak2peak(a); r=b(1);",
                   -math.nan)
        self.check("a=[1/0 1]; b=peak2rms(a); r=b(1);",
                   -math.nan)
        self.check("a=[0 0]; b=peak2rms(a); r=b(1);",
                   -math.nan)
        # No scaling: extreme magnitudes overflow or
        # underflow exactly as the interpreter's plain
        # squares do.
        self.check("a=[1e308 1e308]; b=rms(a); r=b(1);",
                   math.inf)
        self.check("a=[1e308 1e308]; b=peak2rms(a);"
                   " r=b(1);", 0.0)
        self.check("a=[1e-200 1e-200]; b=rssq(a); r=b(1);",
                   0.0)
        self.check("a=[1e-200 1e-200]; b=peak2rms(a);"
                   " r=b(1);", math.inf)
        # Signed zeros: every result is +0 here.
        self.check("a=[-0 -0]; b=rms(a); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 0]; b=peak2peak(a); r=1/b(1);",
                   math.inf)
        self.check("a=[0 -0]; b=peak2peak(a); r=1/b(1);",
                   math.inf)

    def test_empty_shapes(self):
        # Shape preserved as the interpreter collapses
        # it, every empty shape; the peak forms only
        # where no output element needs an empty slice
        # (their error forms are in test_errors_stand).
        for name in ("rms", "rssq"):
            for shape in ("zeros(0,3)", "zeros(3,0)",
                          "zeros(0,0)", "zeros(1,0)",
                          "zeros(0,1)"):
                for form in (f"{name}(a)", f"{name}(a,1)",
                             f"{name}(a,2)",
                             f"{name}(a,'all')",
                             f"{name}(a,'omitnan')"):
                    src = (f"a={shape}; b={form};"
                           " r=numel(b)+size(b,1)*10"
                           "+size(b,2);")
                    self.check(src, float(
                        run_source(src).env["r"].ravel()[0]))
        for src in ("a=zeros(3,0); b=peak2peak(a);"
                    " r=numel(b)+size(b,1)*10+size(b,2);",
                    "a=zeros(0,3); b=peak2peak(a,2);"
                    " r=numel(b)+size(b,1)*10+size(b,2);",
                    "a=zeros(3,0); b=peak2rms(a,1);"
                    " r=numel(b)+size(b,1)*10+size(b,2);",
                    "a=zeros(0,3); b=peak2rms(a,2);"
                    " r=numel(b)+size(b,1)*10+size(b,2);"):
            self.check(src, float(
                run_source(src).env["r"].ravel()[0]))
        # Empty values: rms NaN, rssq +0, in the
        # collapsed shape; scalar context included.
        self.check("a=zeros(0,3); b=rms(a); r=b(1);",
                   math.nan)
        self.check("a=zeros(0,0); b=rms(a); r=b(1);",
                   math.nan)
        self.check("a=zeros(1,0); r=rms(a)+0;", math.nan)
        self.check("a=zeros(0,3); b=rssq(a,1); r=b(3);",
                   0.0)
        self.check("a=zeros(0,1); r=rssq(a)+0;", 0.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # shapes cycle through row/column/matrix
        # extents (1-by-1 included), the form cycles
        # all four names over default, dim 1/2, 'all',
        # 'omitnan' and 'includenan' (peak2peak only
        # under 'omitnan': its included-NaN slice
        # falls back, pinned below). Values are v*2^e
        # with v in -4..4; Inf/-Inf/NaN/-(NaN)/-0/0
        # injected. The result shape and every result
        # element are folded into two modular hashes
        # by an exact code: sign, exponent and the
        # 53-bit significand extracted by exact
        # power-of-two scaling, so a one-ulp or
        # one-position difference anywhere in the
        # 4000 reductions changes the hash. Equal
        # hashes and equal disp output against the
        # interpreter. (The NaN code is sign-blind;
        # the canonical-NaN sign is pinned bitwise
        # above.)
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,9)-4; t=mod(s,89);"
            " e=mod(s,7)-3;"
            " x=v*2^e;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-(0/0);"
            " elseif t==4, x=-0; elseif t==5, x=0; end"
            " a(k)=x; end"
            " d=mod(c,16);"
            " if d==0, b=rms(a);"
            " elseif d==1, b=rms(a,1);"
            " elseif d==2, b=rms(a,2);"
            " elseif d==3, b=rms(a,'all');"
            " elseif d==4, b=rms(a,'omitnan');"
            " elseif d==5, b=rssq(a);"
            " elseif d==6, b=rssq(a,2,'omitnan');"
            " elseif d==7, b=rssq(a,'all');"
            " elseif d==8, b=peak2peak(a,'omitnan');"
            " elseif d==9, b=peak2peak(a,1,'omitnan');"
            " elseif d==10, b=peak2peak(a,2,'omitnan');"
            " elseif d==11, b=peak2peak(a,'all','omitnan');"
            " elseif d==12, b=peak2rms(a);"
            " elseif d==13, b=peak2rms(a,1);"
            " elseif d==14, b=peak2rms(a,'all','omitnan');"
            " else b=rms(a,2,'includenan'); end"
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

    def test_seeded_long_slices_bitwise(self):
        # Long slices hashed the same way, values with
        # spread exponents so the summation order is
        # witnessed in the last bit: a 5000 row (rms,
        # rssq, peak2rms, peak2peak 'omitnan'), a
        # 5000-by-1 column (the lone-column pairwise
        # sum), a 700-by-3 matrix down its columns
        # (NumPy's sequential strided sum), a 3-by-700
        # matrix across its rows, a 50-by-40 'all'
        # (the row-major ravel), and the row again
        # with Inf/NaN/-0/+0 injected under 'omitnan'.
        fold = (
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
            " end")
        gen = (
            " s=mod(s*48271,2147483647);"
            " a(k)=((mod(s,101)-50)/7)*2^(mod(s,31)-15);")
        src = (
            "s=123456789; h1=0; h2=0;"
            " a=zeros(1,5000);"
            " for k=1:5000" + gen + " end"
            " b=rms(a);" + fold +
            " b=rssq(a);" + fold +
            " b=peak2rms(a);" + fold +
            " b=peak2peak(a,'omitnan');" + fold +
            " a=zeros(5000,1);"
            " for k=1:5000" + gen + " end"
            " b=rms(a);" + fold +
            " b=rssq(a,1);" + fold +
            " a=zeros(700,3);"
            " for k=1:2100" + gen + " end"
            " b=rms(a,1);" + fold +
            " b=rssq(a,1);" + fold +
            " b=peak2rms(a,1);" + fold +
            " a=zeros(3,700);"
            " for k=1:2100" + gen + " end"
            " b=rms(a,2);" + fold +
            " b=rssq(a,2);" + fold +
            " a=zeros(50,40);"
            " for k=1:2000" + gen + " end"
            " b=rms(a,'all');" + fold +
            " b=rssq(a,'all');" + fold +
            " b=peak2rms(a,'all');" + fold +
            " a=zeros(1,5000);"
            " for k=1:5000" + gen + " end"
            " a(2500)=1/0; a(2501)=0/0; a(4000)=-0;"
            " a(4001)=0; a(4002)=-(0/0);"
            " b=rms(a,'omitnan');" + fold +
            " b=peak2peak(a,'omitnan');" + fold +
            " b=peak2rms(a,'omitnan');" + fold +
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
        # A user function named rms is the local
        # function, in both paths; an array named rms
        # is indexing.
        self.check("r=rms(3);\nfunction y=rms(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("rms=[7 8]; r=rms(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 4]; b=rssq(a); y=b(1);\nend\n",
                   5.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dimension.
        self.check("a=[3 4]; d=2; b=rms(a,d); r=b(1);",
                   path="interpreter")
        # Case/space flag variants the interpreter
        # normalises itself.
        self.check("a=[3 0/0]; b=rssq(a,'OMITNAN'); r=b(1);",
                   3.0, path="interpreter")
        self.check("a=[3 4]; b=rssq(a,'ALL'); r=b(1);",
                   5.0, path="interpreter")
        # Vecdim and dim >= 3 (a per-element
        # transform in the interpreter).
        self.check("a=[3 4;0 0]; b=rssq(a,[1 2]); r=b(1);",
                   5.0, path="interpreter")
        self.check("a=[3 4;0 0]; b=rssq(a,3); r=b(1);",
                   3.0, path="interpreter")
        # A matrix-literal argument is not an array
        # variable.
        self.check("b=rssq([3 4]); r=b(1);", 5.0,
                   path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[3 4;0 0]; r=rssq(a,1)+1;", 4.0,
                   path="interpreter")
        # A peak2peak slice longer than 1 holding a
        # NaN under 'includenan': NumPy's NaN sign is
        # position-dependent, so the interpreter
        # decides, in either dimension and 'all'.
        self.check("a=[1 0/0]; b=peak2peak(a); r=b(1);",
                   path="interpreter")
        self.check("a=[1;0/0]; b=peak2peak(a,1); r=b(1);",
                   path="interpreter")
        self.check("a=[1 2;3 0/0]; b=peak2peak(a,'all');"
                   " r=b(1);", path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=rms(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(bits(value),
                         bits(float(run_source(
                             "a=[3+4i 0]; b=rms(a); r=b(1);"
                         ).env["r"].ravel()[0])))

    def test_errors_stand(self):
        # A zero, negative or fractional dimension,
        # rms(a,[]), an unknown flag, no argument, a
        # fourth argument, and an empty peak slice
        # are interpreter errors; the compiled path
        # must fall back and reproduce them, never
        # answer silently.
        for src in ("a=[3 4]; b=rms(a,0); r=b(1);",
                    "a=[3 4]; b=rms(a,-1); r=b(1);",
                    "a=[3 4]; b=rms(a,1.5); r=b(1);",
                    "a=[3 4]; b=rms(a,[]); r=b(1);",
                    "a=[3 4]; b=rms(a,'x'); r=b(1);",
                    "b=rms(); r=1;",
                    "a=[3 4]; b=rms(a,1,'omitnan',"
                    "'includenan'); r=b(1);",
                    "a=zeros(0,3); b=peak2peak(a); r=b(1);",
                    "a=zeros(0,0); b=peak2rms(a,2); r=b(1);",
                    "a=zeros(3,0); b=peak2peak(a,2);"
                    " r=b(1);",
                    "a=zeros(1,0); b=peak2rms(a); r=b(1);"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing, interpreter
        # vs binary, same source; exact agreement
        # first, then the medians. Before this step
        # the source fell back, so the interpreter
        # time is the pre-change time.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=mod(i*7919,1000)/1000; end"
               " s=0; for k=1:200, a(1)=k/10000;"
               " b=rms(a); s=s+b(1); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-measure235-") as td:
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
        print(f"rms hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
