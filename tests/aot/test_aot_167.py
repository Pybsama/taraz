#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cumprod in the AOT subset (Plan-2 step 167).

Before this step `a=[1 2 3]; b=cumprod(a);` fell back
("call cumprod"): cumsum compiled (step 163), the cumulative
product did not. Now b = cumprod(a) / cumprod(a,1) /
cumprod(a,2), with an optional literal 'reverse' /
'forward' / 'includenan' flag in any position after a,
compiles with shape preserved (in place allowed; empty
where the interpreter answers -- a zero extent along the
operating dimension is its reshape error and falls back
at run time so the error stands); cumprod(a) in a scalar
context compiles only when
the result is 1-by-1, and scalar cumprod(x) is x itself.

Semantics are the interpreter's _cum_builtin /
_scaled_cumprod, probed before implementation and
replicated exactly: any non-finite element anywhere in the
array (the whole-array check, other slices included)
switches every slice to the plain double cumulative
product seeded with its first element, so 0 * Inf is the
negative NaN and a NaN keeps its sign; all-finite input
splits each factor by frexp, mantissas multiply in long
double in blocks of 512 along the slice renormalised
between blocks, exponents add as integers, and every
position rounds once through ldexp, so
cumprod([1e200 1e200 1e-200]) is [1e200 Inf 1e200] (the
middle truly overflows, the last is finite again), an
underflowed position recovers likewise, a zero after an
overflowed position is signed zero (not the plain
product's NaN), and a signed zero flips with each later
negative factor. The no-dimension form accumulates along
the first non-singleton dimension, as MATLAB. 'omitnan'
(whose answer differs), case/space flag variants the
interpreter normalises itself, dim 3 (an identity copy),
cumprod(a,[]), a non-literal or doubled dimension, a
matrix-literal argument, and complex input stay with the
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
from mr import EvalError, run_source

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotCumprod167(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # replicates the interpreter's scaled/plain
        # cumulative product exactly, and a fallback must
        # reproduce it untouched. One exception,
        # pre-existing and not cumprod's: a NaN created by
        # 0/0 is negative in compiled code and positive in
        # the interpreter, so a propagated NaN's sign
        # differs end to end even though cumprod preserves
        # its input element's sign (pinned separately
        # below). A NaN result therefore checks as NaN,
        # unless expected is -nan (the 0 * Inf case,
        # negative in both paths), whose sign must match
        # bitwise.
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None and math.isnan(expected) \
                    and math.copysign(1.0, expected) < 0:
                self.assertEqual(bits(value), bits(expected),
                                 src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_vector_and_matrix_forms(self):
        # Row vector: default dimension is 2.
        self.check("a=[1 2 3 4]; b=cumprod(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);", 1284.0)
        # Column vector: default dimension is 1.
        self.check("a=[1;2;3]; b=cumprod(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 126.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[1 2;3 4]; b=cumprod(a);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1328.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,1);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1328.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,2);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1332.0)
        # Singleton dimension: identity, shape kept.
        self.check("a=[3 1 2]; b=cumprod(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3;1;2]; b=cumprod(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[5]; b=cumprod(a); r=b(1);", 5.0)
        # The source array is never modified.
        self.check("a=[5 1 4]; b=cumprod(a);"
                   " r=b(3)*100+a(1)*10+a(2);", 2051.0)
        # In place, both dimensions and reverse.
        self.check("a=[1 2;3 4]; a=cumprod(a,1);"
                   " r=a(1,1)*1000+a(2,1)*100+a(1,2)*10+a(2,2);",
                   1328.0)
        self.check("a=[1 2;3 4]; a=cumprod(a,2);"
                   " r=a(1,1)*1000+a(2,1)*100+a(1,2)*10+a(2,2);",
                   1332.0)
        self.check("a=[1 2 3]; a=cumprod(a,'reverse');"
                   " r=a(1)*100+a(2)*10+a(3);", 663.0)
        # In place with a non-finite element: the
        # whole-array scan precedes every store.
        self.check("a=[2 1/0 3]; a=cumprod(a); r=a(3);",
                   math.inf)
        # Reassignment at a new shape in a hot loop.
        self.check("a=[1 2;3 4]; s=0;"
                   " for k=1:50, b=cumprod(a,2); s=s+b(2,2); end"
                   " r=s;", 600.0)
        # disp of the array result.
        src = "a=[1 2;3 4]; b=cumprod(a,2); disp(b); r=b(2,2);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(12.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_reverse_and_flag_forms(self):
        self.check("a=[1 2 3]; b=cumprod(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 663.0)
        self.check("a=[1;2;3]; b=cumprod(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 663.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,'reverse');"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   3384.0)
        self.check("a=[1 2;3 4]; b=cumprod(a,2,'reverse');"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   3224.0)
        # Flag before the dimension, as the interpreter
        # accepts; a later direction overwrites an earlier.
        self.check("a=[1 2;3 4]; b=cumprod(a,'reverse',2);"
                   " r=b(2,2);", 4.0)
        self.check("a=[1 2 3]; b=cumprod(a,'reverse','forward');"
                   " r=b(1)*100+b(2)*10+b(3);", 126.0)
        self.check("a=[1 2 3]; b=cumprod(a,'forward','reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 663.0)
        self.check("a=[1 2 3]; b=cumprod(a,'forward');"
                   " r=b(3);", 6.0)
        # 'includenan' is the default and compiles.
        self.check("a=[2 0/0 3]; b=cumprod(a,'includenan');"
                   " r=b(1);", 2.0)
        self.check("a=[2 0/0 3]; b=cumprod(a,2,'includenan');"
                   " r=b(3);", math.nan)

    def test_scalar_forms(self):
        # Scalar cumprod(x) is x itself, -0 and signed NaN
        # included.
        self.check("r=cumprod(5);", 5.0)
        self.check("x=-0; r=1/cumprod(x);", -math.inf)
        self.check("x=-(0/0); r=cumprod(x);", math.nan)
        self.check("s=3; r=cumprod(s,2);", 3.0)
        self.check("s=-7; r=cumprod(s,'reverse');", -7.0)
        self.check("s=1/0; r=cumprod(s);", math.inf)
        # 1-by-1 array in a scalar context.
        self.check("a=[5]; r=cumprod(a)+1;", 6.0)
        self.check("a=[-0]; r=1/cumprod(a,1);", -math.inf)
        self.check("a=[-(0/0)]; b=cumprod(a,'reverse');"
                   " r=b(1);", math.nan)

    def test_scaled_accumulate(self):
        # The witness cases: a plain double product would
        # end the first at Inf and the second at 0.
        self.check("a=[1e200 1e200 1e-200]; b=cumprod(a);"
                   " r=b(2);", math.inf)
        self.check("a=[1e200 1e200 1e-200]; b=cumprod(a);"
                   " r=b(3);", 1e200)
        self.check("a=[1e-200 1e-200 1e200]; b=cumprod(a);"
                   " r=b(2);", 0.0)
        self.check("a=[1e-200 1e-200 1e200]; b=cumprod(a);"
                   " r=b(3);", 1e-200)
        # Overflow then a zero factor: signed zero, where
        # the plain product gives NaN (Inf * 0).
        self.check("a=[1e308 1e308 0 -1]; b=cumprod(a);"
                   " r=b(2);", math.inf)
        self.check("a=[1e308 1e308 0 -1]; b=cumprod(a);"
                   " r=b(3);", 0.0)
        self.check("a=[1e308 1e308 0 -1]; b=cumprod(a);"
                   " r=1/b(4);", -math.inf)
        # Subnormal boundary: exact powers of two at the
        # smallest normal and below it, recovering after.
        self.check("a=[2^(-511) 2^(-511) 2]; b=cumprod(a);"
                   " r=b(2);", 2.2250738585072014e-308)
        self.check("a=[2^(-512) 2^(-511) 4]; b=cumprod(a);"
                   " r=b(2);", 1.1125369292536007e-308)
        self.check("a=[2^(-512) 2^(-511) 4]; b=cumprod(a);"
                   " r=b(3);", 4.450147717014403e-308)
        # Subnormals: 5e-324 * 0.5 ties to zero, then the
        # carried exponent recovers the exact 1e-323.
        self.check("a=[5e-324 0.5 4]; b=cumprod(a); r=b(2);",
                   0.0)
        self.check("a=[5e-324 0.5 4]; b=cumprod(a); r=b(3);",
                   1e-323)
        self.check("a=[5e-324 3]; b=cumprod(a); r=b(2);",
                   1.5e-323)
        # Reverse at extreme scale.
        self.check("a=[1e-200 1e200 1e200];"
                   " b=cumprod(a,'reverse'); r=b(1);", 1e200)
        # Block boundaries (512/1024) along a long slice,
        # forward, reverse and down columns: the carry
        # renormalisation must land exactly where the
        # interpreter's does, bitwise at every probe.
        for form, probes in (
                ("b=cumprod(a);", (511, 512, 513, 1024, 1200)),
                ("b=cumprod(a,'reverse');", (1, 688, 689, 1200))):
            for k in probes:
                self.check(
                    "a=zeros(1,1200);"
                    " for i=1:1200, a(i)=(1000+i)/999; end"
                    f" {form} r=b({k});")
        self.check(
            "a=zeros(1200,2);"
            " for i=1:1200, a(i,1)=(1000+i)/999;"
            " a(i,2)=999/(1000+i); end"
            " b=cumprod(a,1); r=b(1200,1)*b(1200,2);")

    def test_nan_inf_signed_zero(self):
        self.check("a=[2 0/0 3]; b=cumprod(a); r=b(2);",
                   math.nan)
        self.check("a=[2 0/0 3]; b=cumprod(a); r=b(3);",
                   math.nan)
        self.check("a=[0/0 2]; b=cumprod(a); r=b(1);", math.nan)
        # Signed NaN keeps its sign through the plain
        # product, relative to the input element's own sign
        # in the compiled program (see check() on 0/0
        # creation).
        for seed, done in (
                ("a=[0/0 2]; r=a(1);",
                 "a=[0/0 2]; b=cumprod(a); r=b(2);"),
                ("a=[2 0/0]; r=a(2);",
                 "a=[2 0/0]; b=cumprod(a); r=b(2);"),
                ("a=[-(0/0) 2]; r=a(1);",
                 "a=[-(0/0) 2]; b=cumprod(a); r=b(2);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); r=cumprod(x);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)
        # 0 * Inf and Inf * 0 are the negative NaN, as
        # numpy gives; overflow to Inf then 0 likewise
        # (plain path, Inf present from the start).
        self.check("a=[0 1/0 3]; b=cumprod(a); r=b(2);",
                   -math.nan)
        self.check("a=[1/0 0]; b=cumprod(a); r=b(2);",
                   -math.nan)
        self.check("a=[1e308 1e308 0 1/0]; b=cumprod(a);"
                   " r=b(3);", -math.nan)
        self.check("a=[2 1/0 3]; b=cumprod(a); r=b(3);",
                   math.inf)
        self.check("a=[2 -1/0 3]; b=cumprod(a); r=b(3);",
                   -math.inf)
        # The whole-array check: an Inf in another column
        # switches this column to the plain product, whose
        # overflow does not recover; without it the scaled
        # product recovers to 1e200.
        self.check("a=[1e200 1e200 1;1 1e200 1;1/0 1e-200 1];"
                   " b=cumprod(a,1); r=b(3,2);", math.inf)
        self.check("a=[1e200 1;1e200 1;1e-200 1];"
                   " b=cumprod(a,1); r=b(3,1);", 1e200)
        # A leading -0 stays -0 and flips with each later
        # negative factor (scaled path); the plain path
        # beside Inf agrees.
        self.check("a=[-0 -2 -3]; b=cumprod(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[-0 -2 -3]; b=cumprod(a); r=1/b(2);",
                   math.inf)
        self.check("a=[-0 -2 -3]; b=cumprod(a); r=1/b(3);",
                   -math.inf)
        self.check("a=[1/0 -2 0]; b=cumprod(a,'reverse');"
                   " r=1/b(2);", -math.inf)
        # A NaN column does not touch its neighbour's
        # values (plain path, still exact here).
        self.check("a=[2 0/0;3 4]; b=cumprod(a,1); r=b(2,1);",
                   6.0)
        self.check("a=[2 0/0;3 4]; b=cumprod(a,1); r=b(2,2);",
                   math.nan)

    def test_empty_shapes(self):
        # Shape preserved exactly where the interpreter
        # answers (nonzero operating extent).
        self.check("a=zeros(1,0); b=cumprod(a);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 10.0)
        self.check("a=zeros(0,3); b=cumprod(a);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(3,0); b=cumprod(a,1);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(0,3); b=cumprod(a,2,'reverse');"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 3.0)
        # A zero operating extent is the interpreter's
        # reshape error; the compiled path falls back at
        # run time and the error stands, default dimension
        # included (zeros(0,1) defaults to dim 1 there).
        for src in ("a=zeros(3,0); b=cumprod(a,2); r=1;",
                    "a=zeros(0,3); b=cumprod(a,1); r=1;",
                    "a=zeros(0,1); b=cumprod(a); r=1;",
                    "a=zeros(0,0); b=cumprod(a,'reverse'); r=1;"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_seeded_batch_bitwise(self):
        # 3000 seeded cases in one compiled program: shapes
        # cycle through row/column/matrix extents, the form
        # cycles default/dim1/dim2/reverse kin, and the
        # exponent regime cycles extreme (base 2^-900..
        # 2^900, overflow/underflow and recovery), near 1
        # (mantissa rounding), and +-2^500 (the subnormal/
        # overflow boundary after a few factors). Values
        # are v*2^e/3 (exact generation in both paths);
        # Inf/-Inf/NaN/-0/0/1/-1 injected, so both the
        # scaled and the plain whole-array path run. Every
        # result element is folded into two modular hashes
        # by an exact code: sign, exponent and the 53-bit
        # significand extracted by exact power-of-two
        # scaling, so a one-ulp difference anywhere in the
        # 3000 accumulates changes the hash. Equal hashes
        # and equal disp output against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:3000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " g=mod(c,3);"
            " if g==0, base=mod(c*37,1801)-900;"
            " elseif g==1, base=mod(c*37,7)-3;"
            " else base=(mod(c,2)*2-1)*500; end"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,2001)-1000; t=mod(s,89);"
            " e=base+mod(s,7)-3;"
            " x=v*2^e/3;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-0;"
            " elseif t==4, x=0; elseif t==5, x=1;"
            " elseif t==6, x=-1; end"
            " a(k)=x; end"
            " d=mod(c,6);"
            " if d==0, b=cumprod(a);"
            " elseif d==1, b=cumprod(a,1);"
            " elseif d==2, b=cumprod(a,2);"
            " elseif d==3, b=cumprod(a,1,'reverse');"
            " elseif d==4, b=cumprod(a,2,'reverse');"
            " else b=cumprod(a,'reverse'); end"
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
        # Long slices crossing the 512-block boundary,
        # hashed the same way: a 1500 row (scaled), its
        # reverse, a 3-by-700 matrix along dim 2, and a
        # 1500 row with Inf/NaN/0 injected (plain path).
        # Values near 1 keep the product in range so
        # mantissa bits, not just Inf/0, are hashed.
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
        src = (
            "s=123456789; h1=0; h2=0;"
            " a=zeros(1,1500);"
            " for k=1:1500"
            " s=mod(s*48271,2147483647);"
            " a(k)=(mod(s,2001)-1000)/997+1; end"
            " b=cumprod(a);" + fold +
            " b=cumprod(a,'reverse');" + fold +
            " m=zeros(3,700);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,2001)-1000)/991+1; end"
            " b=cumprod(m,2);" + fold +
            " a(700)=1/0; a(701)=0; a(1200)=0/0;"
            " b=cumprod(a);" + fold +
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
        # A user function named cumprod is the local
        # function, in both paths; an array named cumprod
        # is indexing.
        self.check("r=cumprod(3);\nfunction y=cumprod(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("cumprod=[7 8]; r=cumprod(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(10);\nfunction y=f(x)\n"
                   " a=[x x+1 x+2]; b=cumprod(a); y=b(3);\nend\n",
                   1320.0)

    def test_fallbacks_stay_with_interpreter(self):
        # 'omitnan' compiled since step 187
        # (test_aot_187); pinned here as compiled.
        self.check("a=[2 0/0 3]; b=cumprod(a,'omitnan');"
                   " r=b(3);", 6.0)
        self.check("a=[2 0/0 3]; b=cumprod(a,'omitnan','reverse');"
                   " r=b(1);", 6.0)
        # Case/space flag variants are the interpreter's to
        # normalise.
        self.check("a=[1 2 3]; b=cumprod(a,'REVERSE'); r=b(1);",
                   6.0, path="interpreter")
        self.check("a=[1 2 3]; b=cumprod(a,' reverse ');"
                   " r=b(1);", 6.0, path="interpreter")
        # Dim 3 is an identity copy, the interpreter's.
        self.check("a=[1 2;3 4]; b=cumprod(a,3); r=b(2,2);",
                   4.0, path="interpreter")
        # Non-literal dimension.
        self.check("a=[1 2 3]; d=2; b=cumprod(a,d); r=b(3);",
                   6.0, path="interpreter")
        # A matrix-literal argument is not an array variable.
        self.check("b=cumprod([1 2 3]); r=b(3);", 6.0,
                   path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[1 2 3]; r=cumprod(a)+1;", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; r=cumprod(a,1)+1;", 2.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[1+2i 3+4i]; b=cumprod(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, -5 + 10j)

    def test_errors_stand(self):
        # Bad/doubled dimensions, a bad flag, no argument
        # and cumprod(a,[]) are interpreter errors; the
        # compiled path must fall back and reproduce them,
        # never answer silently.
        for src in ("a=[1 2 3]; b=cumprod(a,0); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,-1); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,1.5); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,1,2); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,'bogus'); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,'all'); r=b(1);",
                    "a=[1 2 3]; b=cumprod(a,[]); r=b(1);",
                    "b=cumprod(); r=1;"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing, interpreter vs
        # binary, same source; exact agreement first, then
        # the medians. Before this step the source fell
        # back, so the interpreter time is the pre-change
        # time.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=1+(mod(i*37,89)-44)/100; end"
               " s=0; for k=1:2000, a(1)=1+k/10000;"
               " b=cumprod(a); s=s+b(1000); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cumprod167-") as td:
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
        print(f"cumprod hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
