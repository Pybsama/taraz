#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cummin in the AOT subset (Plan-2 step 183).

Before this step `a=[3 1 2]; b=cummin(a); r=b(3);` fell
back ("assigned name also called: b", the result not
counted an array) and `x=5; r=cummin(x);` fell back
("call cummin"): cumsum/cumprod/diff/sort/cummax compiled
(steps 163/167/171/175/179), the cumulative minimum did
not. Now b = cummin(a) / cummin(a,dim) with a literal
dimension and exact 'forward'/'reverse'/'omitnan'/
'includenan' flags in any position after the array,
and b = cummin(x[, ...]) on a scalar, compile;
cummin(a, ...) in a scalar context compiles only when
the result is 1-by-1, and scalar cummin(x, ...) is x
except that a NaN x is the canonical positive NaN.

Semantics are the interpreter's _cumminmax_builtin,
probed before implementation and replicated exactly:
NaN omitted by default (a leading NaN run stays the
canonical positive NaN whatever the input NaN's sign,
the minimum resumes after a mid-slice NaN),
'includenan' poisons every position from the first
NaN on in traversal order with that same canonical
NaN, a tie keeps the first element in traversal order
(a +0/-0 pair keeps the first zero's sign), the
no-dimension form works along the first non-singleton
dimension, and a literal dim >= 3 is the identity
copy, signed NaN included. 'omitmissing' /
'includemissing', case/space flag variants, a
non-literal, zero, negative or fractional dimension,
a doubled dimension, a matrix-literal or nested
argument, the two-output [m,i] = cummin(a) index
form, and complex input stay with the interpreter.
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
class TestAotCummin183(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: cummin copies elements
        # untouched or writes the canonical positive
        # NaN, so every result bit is an input bit or
        # that NaN's, in both paths. One exception,
        # pre-existing and not cummin's: a NaN created
        # by 0/0 is negative in compiled code and
        # positive in the interpreter, so the dim >= 3
        # identity copy of such a NaN differs in sign
        # end to end even though the copy preserves its
        # operand's sign (pinned separately below). A
        # NaN result therefore checks as NaN, unless
        # expected is a NaN, whose sign must then match
        # bitwise -- the canonical-NaN cases.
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
        self.check("a=[3 1 2]; b=cummin(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 311.0)
        self.check("a=[2 3 1]; b=cummin(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 221.0)
        # Column vector: default dimension is 1.
        self.check("a=[3;1;2]; b=cummin(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 311.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[3 1;2 4]; b=cummin(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3211.0)
        self.check("a=[3 1;2 4]; b=cummin(a,1);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3211.0)
        self.check("a=[3 1;2 4]; b=cummin(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3212.0)
        self.check("a=[1 4;3 2]; b=cummin(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1312.0)
        # Reverse, flag after or before the dimension,
        # repeated flags (the later one wins), as the
        # interpreter's _cumminmax_builtin accepts them.
        self.check("a=[1 3 2]; b=cummin(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 122.0)
        self.check("a=[3 1 2]; b=cummin(a,'forward');"
                   " r=b(1)*100+b(2)*10+b(3);", 311.0)
        self.check("a=[1 4;3 2]; b=cummin(a,2,'reverse');"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1242.0)
        self.check("a=[1 4;3 2]; b=cummin(a,'reverse',2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1242.0)
        self.check("a=[1 4;3 2]; b=cummin(a,1,'reverse');"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1322.0)
        self.check("a=[1 3 2];"
                   " b=cummin(a,'reverse','forward');"
                   " r=b(1);", 1.0)
        self.check("a=[1 3 2];"
                   " b=cummin(a,'forward',2,'reverse');"
                   " r=b(1);", 1.0)
        # A literal dim >= 3 is the identity copy.
        self.check("a=[2 1]; b=cummin(a,3);"
                   " r=b(1)*10+b(2);", 21.0)
        self.check("a=[2 1]; b=cummin(a,99,'reverse');"
                   " r=b(1)*10+b(2);", 21.0)
        # The source array is never modified.
        self.check("a=[3 1 2]; b=cummin(a);"
                   " r=b(3)*10+a(2);", 11.0)
        # In place, both dimensions and reverse.
        self.check("a=[1 4;3 2]; a=cummin(a,1);"
                   " r=a(1)*1000+a(2)*100+a(3)*10+a(4);",
                   1142.0)
        self.check("a=[1 4;3 2]; a=cummin(a,2,'reverse');"
                   " r=a(1)*1000+a(2)*100+a(3)*10+a(4);",
                   1242.0)
        self.check("a=[3 1 2]; a=cummin(a);"
                   " r=a(1)*100+a(2)*10+a(3);", 311.0)
        # Reassignment in a hot loop.
        self.check("a=[1 4;3 2]; s=0;"
                   " for k=1:50, b=cummin(a,2); s=s+b(4); end"
                   " r=s;", 100.0)
        # disp of the array result.
        src = "a=[1 4;3 2]; b=cummin(a,2); disp(b); r=b(4);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(2.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        # Scalar context on an array: only a 1-by-1
        # result compiles (a bare r=cummin(a) is the
        # array assignment form, as with sort).
        self.check("a=[5]; r=cummin(a)+0;", 5.0)
        self.check("a=[-0]; r=1/cummin(a,2,'reverse');",
                   -math.inf)
        # A NaN element is the canonical positive NaN,
        # whatever its own sign; the dim >= 3 identity
        # keeps the operand's sign (pinned relative to
        # the seed below).
        self.check("a=[-(0/0)]; r=cummin(a)+0;", math.nan)
        self.check("x=-0; r=1/cummin(x,'reverse');",
                   -math.inf)
        self.check("x=7; r=cummin(x,99)+0;", 7.0)
        self.check("x=-(0/0); r=cummin(x)+0;", math.nan)
        self.check("x=-(0/0); r=cummin(x,'includenan')+0;",
                   math.nan)
        # Assignment from a scalar: the 1-by-1 copy.
        self.check("x=5; b=cummin(x); r=b(1);", 5.0)
        self.check("x=-0; b=cummin(x,'reverse',3);"
                   " r=1/b(1);", -math.inf)
        self.check("x=-(0/0); b=cummin(x); r=b(1);",
                   math.nan)
        # The dim >= 3 identity keeps a signed NaN's
        # sign, relative to the operand's own sign in
        # the compiled program (see check() on 0/0
        # creation).
        for seed, done in (
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=cummin(a,3); r=b(1);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); a=[cummin(x,3)]; r=a(1);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); b=cummin(x,99); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)

    def test_nan_inf_signed_zero(self):
        # Omitnan default: a leading NaN run is the
        # canonical positive NaN, then the minimum
        # resumes; a mid-slice NaN is skipped.
        self.check("a=[0/0 1 0]; b=cummin(a); r=b(1);",
                   math.nan)
        self.check("a=[-(0/0) 1 0]; b=cummin(a); r=b(1);",
                   math.nan)
        self.check("a=[0/0 0/0 2 1]; b=cummin(a);"
                   " r=b(3)*10+b(4);", 21.0)
        self.check("a=[1 0/0 0]; b=cummin(a); r=b(2);", 1.0)
        self.check("a=[1 0/0 0]; b=cummin(a,'omitnan');"
                   " r=b(3);", 0.0)
        self.check("a=[0/0 0/0]; b=cummin(a); r=b(2);",
                   math.nan)
        # Reverse omitnan: the trailing NaN run (first
        # in traversal) is canonical, then it resumes.
        self.check("a=[1 0 0/0]; b=cummin(a,'reverse');"
                   " r=b(3);", math.nan)
        self.check("a=[1 0/0 0]; b=cummin(a,'reverse');"
                   " r=b(2);", 0.0)
        # Includenan poisons from the first NaN on in
        # traversal order, canonical positive NaN.
        self.check("a=[1 0/0 0]; b=cummin(a,'includenan');"
                   " r=b(1);", 1.0)
        self.check("a=[1 -(0/0) 0];"
                   " b=cummin(a,'includenan'); r=b(2);",
                   math.nan)
        self.check("a=[1 0/0 0]; b=cummin(a,'includenan');"
                   " r=b(3);", math.nan)
        self.check("a=[1 0/0 0];"
                   " b=cummin(a,'reverse','includenan');"
                   " r=b(1);", math.nan)
        self.check("a=[1 0/0 0];"
                   " b=cummin(a,'reverse','includenan');"
                   " r=b(3);", 0.0)
        # Repeated nan flags: the later one wins.
        self.check("a=[1 0/0];"
                   " b=cummin(a,'includenan','omitnan');"
                   " r=b(2);", 1.0)
        self.check("a=[1 0/0];"
                   " b=cummin(a,'omitnan','includenan');"
                   " r=b(2);", math.nan)
        # A tie keeps the first zero in traversal order.
        self.check("a=[-0 0]; b=cummin(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[-0 0]; b=cummin(a); r=1/b(2);",
                   -math.inf)
        self.check("a=[0 -0]; b=cummin(a); r=1/b(2);",
                   math.inf)
        self.check("a=[-0 0]; b=cummin(a,'reverse');"
                   " r=1/b(1);", math.inf)
        self.check("a=[0 -0]; b=cummin(a,'reverse');"
                   " r=1/b(1);", -math.inf)
        # -Inf is an ordinary minimum; Inf alone stands.
        self.check("a=[1 -1/0 0]; b=cummin(a); r=b(3);",
                   -math.inf)
        self.check("a=[0 -1/0]; b=cummin(a,'reverse');"
                   " r=b(1);", -math.inf)
        self.check("a=[1/0 1/0]; b=cummin(a); r=b(2);",
                   math.inf)
        self.check("a=[1/0 0]; b=cummin(a); r=b(1);",
                   math.inf)
        # Extreme magnitudes order without arithmetic.
        self.check("a=[1e308 -1e308 2^(-1074)];"
                   " b=cummin(a); r=b(2)/(-1e308);", 1.0)
        self.check("a=[-2^(-1074) 0]; b=cummin(a);"
                   " r=b(2)/(-2^(-1074));", 1.0)

    def test_empty_shapes(self):
        # Shape preserved exactly, every empty shape and
        # both directions/dimensions.
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("cummin(a)", "cummin(a,1)",
                         "cummin(a,2,'reverse')",
                         "cummin(a,'includenan')",
                         "cummin(a,3)"):
                self.check(
                    f"a={shape}; b={form};"
                    " r=numel(b)+size(b,1)*10+size(b,2);",
                    float(run_source(
                        f"a={shape}; b={form};"
                        " r=numel(b)+size(b,1)*10+size(b,2);"
                    ).env["r"].ravel()[0]))

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # shapes cycle through row/column/matrix extents
        # (1-by-1 included), the form cycles default,
        # dim 1/2, reverse both ways, includenan both
        # ways, explicit omitnan and the dim-3 identity.
        # Values are v*2^e with v in -4..4, so ties --
        # the first-wins witness -- are frequent;
        # Inf/-Inf/NaN/-(NaN)/-0/0 injected. The result
        # shape and every result element are folded into
        # two modular hashes by an exact code: sign,
        # exponent and the 53-bit significand extracted
        # by exact power-of-two scaling, so a one-ulp or
        # one-position difference anywhere in the 4000
        # cumulative minima changes the hash. Equal
        # hashes and equal disp output against the
        # interpreter. (The NaN code is sign-blind; the
        # canonical-NaN sign is pinned bitwise above.)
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
            " d=mod(c,10);"
            " if d==0, b=cummin(a);"
            " elseif d==1, b=cummin(a,1);"
            " elseif d==2, b=cummin(a,2);"
            " elseif d==3, b=cummin(a,'reverse');"
            " elseif d==4, b=cummin(a,1,'reverse');"
            " elseif d==5, b=cummin(a,2,'reverse');"
            " elseif d==6, b=cummin(a,'includenan');"
            " elseif d==7, b=cummin(a,'reverse','includenan');"
            " elseif d==8, b=cummin(a,'omitnan');"
            " else b=cummin(a,3); end"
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
        # Long slices hashed the same way: a 5000 row
        # forward, reverse and includenan, a 700-by-3
        # matrix down its columns, a 3-by-700 matrix
        # across its rows reverse, and a 5000 row with
        # Inf/NaN/-0/+0 injected. Values (mod 101)/7 keep
        # ties frequent at length.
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
            " a=zeros(1,5000);"
            " for k=1:5000"
            " s=mod(s*48271,2147483647);"
            " a(k)=(mod(s,101)-50)/7; end"
            " b=cummin(a);" + fold +
            " b=cummin(a,'reverse');" + fold +
            " m=zeros(700,3);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,101)-50)/7; end"
            " b=cummin(m,1);" + fold +
            " w=zeros(3,700);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " w(k)=(mod(s,101)-50)/7; end"
            " b=cummin(w,2,'reverse');" + fold +
            " a(2500)=1/0; a(2501)=0/0; a(4000)=-0;"
            " a(4001)=0; a(4002)=-(0/0);"
            " b=cummin(a);" + fold +
            " b=cummin(a,'includenan');" + fold +
            " b=cummin(a,'reverse','includenan');" + fold +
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
        # A user function named cummin is the local
        # function, in both paths; an array named cummin
        # is indexing.
        self.check("r=cummin(3);\nfunction y=cummin(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("cummin=[7 8]; r=cummin(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(10);\nfunction y=f(x)\n"
                   " a=[x+9 x+1 x]; b=cummin(a); y=b(2);\nend\n",
                   11.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dimension.
        self.check("a=[3 1 2]; d=2; b=cummin(a,d); r=b(3);",
                   1.0, path="interpreter")
        # The missing-value aliases keep the
        # interpreter's answer.
        self.check("a=[1 0/0]; b=cummin(a,'omitmissing');"
                   " r=b(2);", 1.0, path="interpreter")
        self.check("a=[1 0/0 0];"
                   " b=cummin(a,'includemissing');"
                   " r=b(3)~=b(3);", 1.0, path="interpreter")
        # Case/space flag variants the interpreter
        # normalises itself.
        self.check("a=[3 1 2]; b=cummin(a,'REVERSE');"
                   " r=b(1);", 1.0, path="interpreter")
        self.check("a=[3 1 2]; b=cummin(a,' reverse ');"
                   " r=b(1);", 1.0, path="interpreter")
        # A matrix-literal or nested argument is not an
        # array variable.
        self.check("b=cummin([3 1 2]); r=b(3);", 1.0,
                   path="interpreter")
        self.check("a=[3 1 2]; b=cummin(cummin(a)); r=b(3);",
                   1.0, path="interpreter")
        # The two-output index form.
        self.check("a=[3 1 2]; [b,i]=cummin(a);"
                   " r=i(3)*10+b(3);", 21.0,
                   path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[1 3;2 4]; r=cummin(a,2)+1;", 2.0,
                   path="interpreter")
        self.check("a=[3 1 2]; r=cummin(a)+1;", 4.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 1]; b=cummin(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 2 + 1j)

    def test_errors_stand(self):
        # A zero, negative or fractional dimension, a
        # doubled dimension, cummin(a,[]), an unknown
        # flag and no argument are interpreter errors;
        # the compiled path must fall back and reproduce
        # them, never answer silently.
        for src in ("a=[2 1]; b=cummin(a,0); r=b(1);",
                    "a=[2 1]; b=cummin(a,-1); r=b(1);",
                    "a=[2 1]; b=cummin(a,1.5); r=b(1);",
                    "a=[2 1]; b=cummin(a,1,2); r=b(1);",
                    "a=[2 1]; b=cummin(a,[]); r=b(1);",
                    "a=[2 1]; b=cummin(a,'x'); r=b(1);",
                    "b=cummin(); r=1;"):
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
        src = ("a=zeros(1,200);"
               " for i=1:200, a(i)=mod(i*7919,200)/200; end"
               " s=0; for k=1:100, a(1)=k/10000;"
               " b=cummin(a); s=s+b(100)+b(200); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cummin183-") as td:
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
        print(f"cummin hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
