#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for diff in the AOT subset (Plan-2 step 171).

Before this step `a=[1 4 9]; b=diff(a);` fell back
("call diff"): cumsum/cumprod compiled (steps 163/167),
the difference did not. Now b = diff(a) / diff(a,n) /
diff(a,n,dim) with literal nonnegative integer n and
literal dim 1 or 2, and b = diff(x[,n[,dim]]) on a
scalar, compile; diff(a, ...) in a scalar context
compiles only when the result is 1-by-1, and scalar
diff(x,0) is x.

Semantics are the interpreter's _diff_builtin / np.diff,
probed before implementation and replicated exactly:
plain double subtraction repeated n times along the
dimension, never a binomial closed form (diff([1e16 1
-1e16],2) is 0, where the closed form gives -2), so
rounding, signed zeros and NaN signs match at every
pass. The no-dimension form works along the first
non-singleton dimension and a size-<=1 input (scalar,
1-by-1, any empty shape) is 0-by-0; an explicit
dimension shrinks its extent by n floored at 0; n = 0
is a copy and ignores even a literal dim 99, as the
interpreter returns before validating it. A non-literal
or negative/fractional n, dim 3 with n >= 1 (a 3-D
empty), diff(a,[]), a matrix-literal or nested
argument, and complex input stay with the interpreter.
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
class TestAotDiff171(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # repeats the interpreter's plain double
        # subtraction exactly, and a fallback must
        # reproduce it untouched. One exception,
        # pre-existing and not diff's: a NaN created by
        # 0/0 is negative in compiled code and positive
        # in the interpreter, so a propagated NaN's sign
        # differs end to end even though diff preserves
        # its operand's sign (pinned separately below).
        # A NaN result therefore checks as NaN, unless
        # expected is -nan (the Inf-Inf case, negative
        # in both paths), whose sign must match bitwise.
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
        self.check("a=[1 4 9]; b=diff(a);"
                   " r=b(1)*10+b(2);", 35.0)
        # Column vector: default dimension is 1.
        self.check("a=[1;4;9]; b=diff(a);"
                   " r=b(1)*10+b(2);", 35.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[1 2;4 9]; b=diff(a);"
                   " r=b(1)*10+b(2);", 37.0)
        self.check("a=[1 2;4 9]; b=diff(a,1,1);"
                   " r=b(1)*10+b(2);", 37.0)
        self.check("a=[1 2;4 9]; b=diff(a,1,2);"
                   " r=b(1)*10+b(2);", 15.0)
        # Higher orders, both dimensions.
        self.check("a=[1 4 9 16]; b=diff(a,2);"
                   " r=b(1)*10+b(2);", 22.0)
        self.check("a=[1 4 9 16 25]; b=diff(a,3);"
                   " r=b(1)*10+b(2);", 0.0)
        self.check("a=[1 2;4 9;9 16]; b=diff(a,2,1);"
                   " r=b(1)*10+b(2);", 20.0)
        self.check("a=[1 4 9;2 8 18]; b=diff(a,2,2);"
                   " r=b(1)*10+b(2);", 24.0)
        # n = 0 is a copy, shape and values, and a
        # literal dim past 2 is ignored there, as the
        # interpreter returns before validating it.
        self.check("a=[1 4 9]; b=diff(a,0);"
                   " r=b(1)*100+b(2)*10+b(3);", 149.0)
        self.check("a=[1 4 9]; b=diff(a,0,3); r=b(3);", 9.0)
        self.check("a=[1 4 9]; b=diff(a,0,99); r=b(3);", 9.0)
        # The source array is never modified.
        self.check("a=[1 4 9]; b=diff(a);"
                   " r=b(2)*10+a(3);", 59.0)
        # In place, both dimensions and n = 0.
        self.check("a=[1 2;4 9]; a=diff(a,1,1);"
                   " r=a(1)*10+a(2);", 37.0)
        self.check("a=[1 2;4 9]; a=diff(a,1,2);"
                   " r=a(1)*10+a(2);", 15.0)
        self.check("a=[1 4 9]; a=diff(a,0); r=a(3);", 9.0)
        self.check("a=[1 4 9 16]; a=diff(a,2);"
                   " r=a(1)*10+a(2);", 22.0)
        # Reassignment at a new shape in a hot loop.
        self.check("a=[1 2;4 9]; s=0;"
                   " for k=1:50, b=diff(a,1,2); s=s+b(2); end"
                   " r=s;", 250.0)
        # disp of the array result.
        src = "a=[1 2;4 9]; b=diff(a,1,2); disp(b); r=b(2);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(5.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        # Scalar context on an array: only a 1-by-1
        # result compiles (a bare r=diff(a) is the array
        # assignment form, as with cumprod).
        self.check("a=[1 3]; r=diff(a)+0;", 2.0)
        self.check("a=[1 4 9]; r=diff(a,2)+0;", 2.0)
        self.check("a=[1;4]; r=diff(a,1,1)+0;", 3.0)
        self.check("a=[5]; r=diff(a,0)+0;", 5.0)
        self.check("a=[1 3]; r=diff(a)+1;", 3.0)
        # Scalar diff(x,0) is x itself, -0 included; a
        # literal dim past 2 is ignored there too.
        self.check("r=diff(5,0);", 5.0)
        self.check("x=-0; r=1/diff(x,0);", -math.inf)
        self.check("x=7; r=diff(x,0,99)+0;", 7.0)
        # Assignment from a scalar: the empty shapes of
        # the same rules, and the n = 0 copy.
        self.check("x=5; b=diff(x);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("x=5; b=diff(x,2);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("x=5; b=diff(x,1,1);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("x=5; b=diff(x,1,2);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("x=5; b=diff(x,0); r=b(1);", 5.0)
        self.check("x=5; b=diff(x,0,99); r=b(1);", 5.0)

    def test_repeated_subtraction_exact(self):
        # The witness case: repeated subtraction gives
        # 0, the binomial closed form -2.
        self.check("a=[1e16 1 -1e16]; b=diff(a,2); r=b(1);",
                   0.0)
        # Overflow at a pass, then recovery of sign.
        self.check("a=[-1e308 1e308]; b=diff(a); r=b(1);",
                   math.inf)
        self.check("a=[1e308 -1e308]; b=diff(a); r=b(1);",
                   -math.inf)
        # Subnormal boundary: exact powers of two.
        self.check("a=[0 2^(-1074) 3*2^(-1074)];"
                   " b=diff(a); r=b(2)/2^(-1074);", 2.0)
        self.check("a=[2^(-1022) 0]; b=diff(a);"
                   " r=b(1)/2^(-1022);", -1.0)
        # Long slices, hashed element by element below;
        # here the endpoints of a 5000 row at n = 1, 2.
        self.check(
            "a=zeros(1,5000);"
            " for i=1:5000, a(i)=(mod(i*37,89)-44)/7; end"
            " b=diff(a); r=b(1)+b(4999);")
        self.check(
            "a=zeros(1,5000);"
            " for i=1:5000, a(i)=(mod(i*37,89)-44)/7; end"
            " b=diff(a,2); r=b(1)+b(4998);")

    def test_nan_inf_signed_zero(self):
        self.check("a=[0/0 1]; b=diff(a); r=b(1);", math.nan)
        self.check("a=[1 0/0]; b=diff(a); r=b(1);", math.nan)
        self.check("a=[1/0 1]; b=diff(a); r=b(1);", -math.inf)
        self.check("a=[1 1/0]; b=diff(a); r=b(1);", math.inf)
        # Inf - Inf is the negative NaN, as numpy gives.
        self.check("a=[1/0 1/0]; b=diff(a); r=b(1);",
                   -math.nan)
        self.check("a=[-1/0 -1/0]; b=diff(a); r=b(1);",
                   -math.nan)
        # A signed NaN keeps its sign through the
        # subtraction, relative to the operand's own
        # sign in the compiled program (see check() on
        # 0/0 creation).
        for seed, done in (
                ("a=[0/0 1]; r=a(1);",
                 "a=[0/0 1]; b=diff(a); r=b(1);"),
                ("a=[1 0/0]; r=a(2);",
                 "a=[1 0/0]; b=diff(a); r=b(1);"),
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=diff(a); r=b(1);"),
                ("a=[1 -(0/0)]; r=a(2);",
                 "a=[1 -(0/0)]; b=diff(a); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)
        # Signed zeros: -0 - 0 is -0, 0 - (-0) is +0,
        # -0 - (-0) is +0.
        self.check("a=[0 -0 0]; b=diff(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[0 -0 0]; b=diff(a); r=1/b(2);",
                   math.inf)
        self.check("a=[-0 -0]; b=diff(a); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 0]; b=diff(a); r=1/b(1);",
                   math.inf)

    def test_empty_shapes(self):
        # Default dimension: any size-<=1 input is
        # 0-by-0, whatever its shape.
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)", "[5]"):
            self.check(
                f"a={shape}; b=diff(a);"
                " r=numel(b)+size(b,1)*10+size(b,2);", 0.0)
            self.check(
                f"a={shape}; b=diff(a,2);"
                " r=numel(b)+size(b,1)*10+size(b,2);", 0.0)
        # Explicit dimension: the extent shrinks by n
        # floored at 0, a zero extent stays zero.
        self.check("a=zeros(0,3); b=diff(a,1,1);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(0,3); b=diff(a,1,2);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        self.check("a=zeros(3,0); b=diff(a,1,1);"
                   " r=size(b,1)*10+size(b,2);", 20.0)
        self.check("a=zeros(3,0); b=diff(a,1,2);"
                   " r=size(b,1)*10+size(b,2);", 30.0)
        self.check("a=[5]; b=diff(a,1,1);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=[5]; b=diff(a,1,2);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        # n past the extent: empty along that dimension,
        # the other extent kept.
        self.check("a=[1 2]; b=diff(a,5);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("a=[1 2;3 4]; b=diff(a,5,1);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        self.check("a=[1 2;3 4]; b=diff(a,5,2);"
                   " r=size(b,1)*10+size(b,2);", 20.0)
        self.check("a=[1 2;3 4]; b=diff(a,2,1);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        # n = 0 keeps an empty shape exactly.
        self.check("a=zeros(0,3); b=diff(a,0);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(3,0); b=diff(a,0,99);"
                   " r=size(b,1)*10+size(b,2);", 30.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # shapes cycle through row/column/matrix extents
        # (1-by-1 included), the form cycles default,
        # n = 0, 2, 3 and dim 1/2 at n = 1, 2, and the
        # exponent regime cycles extreme (base 2^-900..
        # 2^900, overflow to Inf and back), near 1
        # (mantissa rounding) and +-2^500. Values are
        # v*2^e/3 (exact generation in both paths);
        # Inf/-Inf/NaN/-0/0/1/-1 injected. The result
        # shape and every result element are folded into
        # two modular hashes by an exact code: sign,
        # exponent and the 53-bit significand extracted
        # by exact power-of-two scaling, so a one-ulp
        # difference anywhere in the 4000 differences
        # changes the hash. Equal hashes and equal disp
        # output against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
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
            " d=mod(c,8);"
            " if d==0, b=diff(a);"
            " elseif d==1, b=diff(a,0);"
            " elseif d==2, b=diff(a,2);"
            " elseif d==3, b=diff(a,1,1);"
            " elseif d==4, b=diff(a,1,2);"
            " elseif d==5, b=diff(a,2,1);"
            " elseif d==6, b=diff(a,2,2);"
            " else b=diff(a,3); end"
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
        # Long slices hashed the same way: a 5000 row at
        # n = 1 and n = 2, a 700-by-3 matrix down its
        # columns at n = 1 and n = 2, and a 5000 row
        # with Inf/NaN/-0 injected. Values near 1 keep
        # mantissa bits, not just Inf/0, in the hash.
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
            " a(k)=(mod(s,2001)-1000)/997; end"
            " b=diff(a);" + fold +
            " b=diff(a,2);" + fold +
            " m=zeros(700,3);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,2001)-1000)/991; end"
            " b=diff(m,1,1);" + fold +
            " b=diff(m,2,1);" + fold +
            " a(2500)=1/0; a(2501)=1/0; a(4000)=0/0;"
            " a(4001)=-0;"
            " b=diff(a);" + fold +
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
        # A user function named diff is the local
        # function, in both paths; an array named diff
        # is indexing.
        self.check("r=diff(3);\nfunction y=diff(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("diff=[7 8]; r=diff(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(10);\nfunction y=f(x)\n"
                   " a=[x x+1 x+9]; b=diff(a); y=b(2);\nend\n",
                   8.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal n and dimension.
        self.check("a=[1 4 9]; n=1; b=diff(a,n); r=b(2);",
                   5.0, path="interpreter")
        self.check("a=[1 2;4 9]; d=2; b=diff(a,1,d);"
                   " r=b(2);", 5.0, path="interpreter")
        # Dim 3 with n >= 1 is a 3-D empty.
        self.check("a=[1 2;3 4]; b=diff(a,1,3);"
                   " r=numel(b)+size(b,1)*10+size(b,2);",
                   22.0, path="interpreter")
        # n = 0 copies the interpreter ignores a
        # non-literal-shaped dim for; only a literal
        # positive dim compiles there.
        self.check("a=[1 2]; b=diff(a,0,'x'); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 2]; b=diff(a,0,0); r=b(2);",
                   2.0, path="interpreter")
        self.check("a=[1 2]; b=diff(a,0,1.5); r=b(2);",
                   2.0, path="interpreter")
        # A matrix-literal or nested argument is not an
        # array variable.
        self.check("b=diff([1 2 4]); r=b(2);", 2.0,
                   path="interpreter")
        self.check("a=[1 4 9]; b=diff(diff(a)); r=b(1);",
                   2.0, path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[1 3;2 6]; r=diff(a,1,2)+1;", 3.0,
                   path="interpreter")
        self.check("a=[1 4 9]; r=diff(a)+1;", 4.0,
                   path="interpreter")
        # Scalar diff(x) in a scalar context is [],
        # never a compiled 0.
        src = "x=5; disp(diff(x)); r=1;"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(bits(value), bits(1.0))
        self.assertEqual(out.getvalue().splitlines(),
                         run_source(src).output)
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[1+2i 4+5i]; b=diff(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3 + 3j)

    def test_errors_stand(self):
        # A negative/fractional n, a zero dimension with
        # n >= 1, diff(a,[]), a string argument, a fourth
        # argument and no argument are interpreter
        # errors; the compiled path must fall back and
        # reproduce them, never answer silently.
        for src in ("a=[1 2]; b=diff(a,-1); r=b(1);",
                    "a=[1 2]; b=diff(a,1.5); r=b(1);",
                    "a=[1 2]; b=diff(a,1,0); r=b(1);",
                    "a=[1 2]; b=diff(a,[]); r=b(1);",
                    "a=[1 2]; b=diff(a,1,[]); r=b(1);",
                    "a=[1 2]; b=diff(a,'x'); r=b(1);",
                    "a=[1 2]; b=diff(a,1,'x'); r=b(1);",
                    "a=[1 2]; b=diff(a,1,1,1); r=b(1);",
                    "b=diff(); r=1;"):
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
               " b=diff(a); s=s+b(999); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-diff171-") as td:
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
        print(f"diff hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
