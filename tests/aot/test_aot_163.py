#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cumsum in the AOT subset (Plan-2 step 163).

Before this step `a=[1 2 3]; b=cumsum(a);` fell back ("call
cumsum"): every scalar reduction compiled (sum/mean/prod/
min/max/any/all/std/var/median/range/norm), the cumulative
sum did not. Now b = cumsum(a) / cumsum(a,1) / cumsum(a,2),
with an optional literal 'reverse' / 'forward' /
'includenan' flag in any position after a, compiles with
shape preserved (empty included, in place allowed);
cumsum(a) in a scalar context compiles only when the
result is 1-by-1, and scalar cumsum(x) is x itself.

Semantics are the interpreter's _cum_builtin, probed before
implementation and replicated exactly: numpy accumulate in
long double, rounded to double at every position, seeded
with the slice's first element itself -- so a leading -0
stays -0, a signed NaN keeps its sign, cumsum([1e16 1 1
-1e16]) ends at 2 (a double accumulate ends at 0), and
cumsum([1e308 1e308 -1e308]) is [1e308 Inf 1e308] (the
middle rounding overflows while the long-double running
value stays finite). The no-dimension form accumulates
along the first non-singleton dimension, as MATLAB.
'omitnan' (whose answer differs), case/space flag variants
the interpreter normalises itself, dim 3 (an identity
copy), cumsum(a,[]), a non-literal or doubled dimension, a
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
class TestAotCumsum163(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: the compiled helper
        # replicates the interpreter's long-double
        # accumulate exactly, and a fallback must reproduce
        # it untouched. One exception, pre-existing and not
        # cumsum's: a NaN created by 0/0 is negative in
        # compiled code and positive in the interpreter, so
        # a propagated NaN's sign differs end to end even
        # though cumsum preserves its input element's sign
        # (pinned separately below). A NaN result therefore
        # checks as NaN, unless expected is -nan (the
        # Inf + -Inf case, negative in both paths), whose
        # sign must match bitwise.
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
        self.check("a=[1 2 3 4]; b=cumsum(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);", 1370.0)
        # Column vector: default dimension is 1.
        self.check("a=[1;2;3]; b=cumsum(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 136.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[1 2;3 4]; b=cumsum(a);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1426.0)
        self.check("a=[1 2;3 4]; b=cumsum(a,1);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1426.0)
        self.check("a=[1 2;3 4]; b=cumsum(a,2);"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   1337.0)
        # Singleton dimension: identity, shape kept.
        self.check("a=[3 1 2]; b=cumsum(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[3;1;2]; b=cumsum(a,2);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[5]; b=cumsum(a); r=b(1);", 5.0)
        # The source array is never modified.
        self.check("a=[5 1 4]; b=cumsum(a);"
                   " r=b(3)*100+a(1)*10+a(2);", 1051.0)
        # In place, both dimensions and reverse.
        self.check("a=[1 2;3 4]; a=cumsum(a,1);"
                   " r=a(1,1)*1000+a(2,1)*100+a(1,2)*10+a(2,2);",
                   1426.0)
        self.check("a=[1 2;3 4]; a=cumsum(a,2);"
                   " r=a(1,1)*1000+a(2,1)*100+a(1,2)*10+a(2,2);",
                   1337.0)
        self.check("a=[1 2 3]; a=cumsum(a,'reverse');"
                   " r=a(1)*100+a(2)*10+a(3);", 653.0)
        # Reassignment at a new shape in a hot loop.
        self.check("a=[1 2;3 4]; s=0;"
                   " for k=1:50, b=cumsum(a,2); s=s+b(2,2); end"
                   " r=s;", 350.0)
        # disp of the array result.
        src = "a=[1 2;3 4]; b=cumsum(a,2); disp(b); r=b(2,2);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(7.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_reverse_and_flag_forms(self):
        self.check("a=[1 2 3]; b=cumsum(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 653.0)
        self.check("a=[1;2;3]; b=cumsum(a,'reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 653.0)
        self.check("a=[1 2;3 4]; b=cumsum(a,'reverse');"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   4364.0)
        self.check("a=[1 2;3 4]; b=cumsum(a,2,'reverse');"
                   " r=b(1,1)*1000+b(2,1)*100+b(1,2)*10+b(2,2);",
                   3724.0)
        # Flag before the dimension, as the interpreter
        # accepts; a later direction overwrites an earlier.
        self.check("a=[1 2;3 4]; b=cumsum(a,'reverse',2);"
                   " r=b(2,2);", 4.0)
        self.check("a=[1 2 3]; b=cumsum(a,'reverse','forward');"
                   " r=b(1)*100+b(2)*10+b(3);", 136.0)
        self.check("a=[1 2 3]; b=cumsum(a,'forward','reverse');"
                   " r=b(1)*100+b(2)*10+b(3);", 653.0)
        self.check("a=[1 2 3]; b=cumsum(a,'forward');"
                   " r=b(3);", 6.0)
        # 'includenan' is the default and compiles.
        self.check("a=[1 0/0 3]; b=cumsum(a,'includenan');"
                   " r=b(1);", 1.0)
        self.check("a=[1 0/0 3]; b=cumsum(a,2,'includenan');"
                   " r=b(3);", math.nan)

    def test_scalar_forms(self):
        # Scalar cumsum(x) is x itself, -0 and signed NaN
        # included.
        self.check("r=cumsum(5);", 5.0)
        self.check("x=-0; r=1/cumsum(x);", -math.inf)
        self.check("x=-(0/0); r=cumsum(x);", math.nan)
        self.check("s=3; r=cumsum(s,2);", 3.0)
        self.check("s=-7; r=cumsum(s,'reverse');", -7.0)
        # 1-by-1 array in a scalar context.
        self.check("a=[5]; r=cumsum(a)+1;", 6.0)
        self.check("a=[-0]; r=1/cumsum(a,1);", -math.inf)
        self.check("a=[-(0/0)]; b=cumsum(a,'reverse');"
                   " r=b(1);", math.nan)

    def test_long_double_accumulate(self):
        # The witness cases: a double accumulate would end
        # the first at 0 and keep the second at Inf.
        self.check("a=[1e16 1 1 -1e16]; b=cumsum(a); r=b(4);",
                   2.0)
        self.check("a=[1e16 1 1 -1e16]; b=cumsum(a); r=b(3);",
                   1.0000000000000002e16)
        self.check("a=[1e308 1e308 -1e308]; b=cumsum(a);"
                   " r=b(2);", math.inf)
        self.check("a=[1e308 1e308 -1e308]; b=cumsum(a);"
                   " r=b(3);", 1e308)
        self.check("a=[1e308 1e308 -1e308 -1e308];"
                   " b=cumsum(a); r=b(4);", 0.0)
        # Subnormals accumulate exactly.
        self.check("a=[5e-324 5e-324 -5e-324]; b=cumsum(a);"
                   " r=b(2);", 1e-323)
        self.check("a=[5e-324 5e-324 -5e-324]; b=cumsum(a);"
                   " r=b(3);", 5e-324)
        # Reverse at extreme scale.
        self.check("a=[-1e308 1e308 1e308];"
                   " b=cumsum(a,'reverse'); r=b(1);", 1e308)

    def test_nan_inf_signed_zero(self):
        self.check("a=[1 0/0 3]; b=cumsum(a); r=b(2);",
                   math.nan)
        self.check("a=[1 0/0 3]; b=cumsum(a); r=b(3);",
                   math.nan)
        self.check("a=[0/0 1]; b=cumsum(a); r=b(1);", math.nan)
        # Signed NaN keeps its sign through the accumulate,
        # relative to the input element's own sign in the
        # compiled program (see check() on 0/0 creation).
        for seed, done in (
                ("a=[0/0 1]; r=a(1);",
                 "a=[0/0 1]; b=cumsum(a); r=b(2);"),
                ("a=[1 0/0]; r=a(2);",
                 "a=[1 0/0]; b=cumsum(a); r=b(2);"),
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=cumsum(a); r=b(2);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); r=cumsum(x);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)
        # Inf + -Inf is the negative NaN, as numpy gives.
        self.check("a=[1/0 -1/0 3]; b=cumsum(a); r=b(2);",
                   -math.nan)
        self.check("a=[1 1/0 3]; b=cumsum(a); r=b(3);",
                   math.inf)
        self.check("a=[1 -1/0 3]; b=cumsum(a); r=b(3);",
                   -math.inf)
        # A leading -0 stays -0 (seeded, not 0 + -0); the
        # next sum is +0.
        self.check("a=[-0 0 -0]; b=cumsum(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[-0 0 -0]; b=cumsum(a); r=1/b(2);",
                   math.inf)
        self.check("a=[-0 0 -0]; b=cumsum(a); r=1/b(3);",
                   math.inf)
        self.check("a=[0 -0]; b=cumsum(a,'reverse');"
                   " r=1/b(2);", -math.inf)
        # A NaN column does not touch its neighbour.
        self.check("a=[1 0/0;3 4]; b=cumsum(a,1); r=b(2,1);",
                   4.0)
        self.check("a=[1 0/0;3 4]; b=cumsum(a,1); r=b(2,2);",
                   math.nan)

    def test_empty_shapes(self):
        # Shape preserved exactly, every empty form.
        self.check("a=zeros(1,0); b=cumsum(a);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 10.0)
        self.check("a=zeros(0,3); b=cumsum(a);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(3,0); b=cumsum(a,2);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 30.0)
        self.check("a=zeros(0,0); b=cumsum(a,'reverse');"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 0.0)

    def test_seeded_batch_bitwise(self):
        # 3000 seeded cases in one compiled program: shapes
        # cycle through row/column/matrix/empty-ish extents,
        # the form cycles default/dim1/dim2/reverse kin,
        # values are v*2^e/3 with a per-case base exponent
        # spanning 2^-900..2^900 (exact generation in both
        # paths: 2^e and the scaling are exact, /3 rounds
        # correctly), Inf/-Inf/NaN/-0 injected. Every result
        # element is folded into two modular hashes by an
        # exact code: sign, exponent and the 53-bit
        # significand extracted by exact power-of-two
        # scaling, so a one-ulp difference anywhere in the
        # 3000 accumulates changes the hash. Equal hashes
        # and equal disp output against the interpreter.
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:3000"
            " nr=1+mod(c,5); nc=1+mod(c*7,6);"
            " a=zeros(nr,nc);"
            " base=mod(c*37,1801)-900;"
            " for k=1:nr*nc"
            " s=mod(s*48271,2147483647);"
            " v=mod(s,2001)-1000; t=mod(s,89);"
            " e=base+mod(s,7)-3;"
            " x=v*2^e/3;"
            " if t==0, x=1/0; elseif t==1, x=-1/0;"
            " elseif t==2, x=0/0; elseif t==3, x=-0; end"
            " a(k)=x; end"
            " d=mod(c,6);"
            " if d==0, b=cumsum(a);"
            " elseif d==1, b=cumsum(a,1);"
            " elseif d==2, b=cumsum(a,2);"
            " elseif d==3, b=cumsum(a,1,'reverse');"
            " elseif d==4, b=cumsum(a,2,'reverse');"
            " else b=cumsum(a,'reverse'); end"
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

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named cumsum is the local
        # function, in both paths; an array named cumsum is
        # indexing.
        self.check("r=cumsum(3);\nfunction y=cumsum(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("cumsum=[7 8]; r=cumsum(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(10);\nfunction y=f(x)\n"
                   " a=[x x+1 x+2]; b=cumsum(a); y=b(3);\nend\n",
                   33.0)

    def test_fallbacks_stay_with_interpreter(self):
        # 'omitnan' compiled since step 187
        # (test_aot_187); pinned here as compiled.
        self.check("a=[1 0/0 3]; b=cumsum(a,'omitnan');"
                   " r=b(3);", 4.0)
        self.check("a=[1 0/0 3]; b=cumsum(a,'omitnan','reverse');"
                   " r=b(1);", 4.0)
        # Case/space flag variants are the interpreter's to
        # normalise.
        self.check("a=[1 2 3]; b=cumsum(a,'REVERSE'); r=b(1);",
                   6.0, path="interpreter")
        self.check("a=[1 2 3]; b=cumsum(a,' reverse ');"
                   " r=b(1);", 6.0, path="interpreter")
        # Dim 3 is an identity copy, the interpreter's.
        self.check("a=[1 2;3 4]; b=cumsum(a,3); r=b(2,2);",
                   4.0, path="interpreter")
        # Non-literal dimension.
        self.check("a=[1 2 3]; d=2; b=cumsum(a,d); r=b(3);",
                   6.0, path="interpreter")
        # A matrix-literal argument is not an array variable.
        self.check("b=cumsum([1 2 3]); r=b(3);", 6.0,
                   path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[1 2 3]; r=cumsum(a)+1;", 2.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; r=cumsum(a,1)+1;", 2.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[1+2i 3+4i]; b=cumsum(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 4 + 6j)

    def test_errors_stand(self):
        # Bad/doubled dimensions, a bad flag, no argument
        # and cumsum(a,[]) are interpreter errors; the
        # compiled path must fall back and reproduce them,
        # never answer silently.
        for src in ("a=[1 2 3]; b=cumsum(a,0); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,-1); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,1.5); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,1,2); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,'bogus'); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,'all'); r=b(1);",
                    "a=[1 2 3]; b=cumsum(a,[]); r=b(1);",
                    "b=cumsum(); r=1;"):
            with self.assertRaises(EvalError, msg=src):
                run_aot(src, "r")
            with self.assertRaises(EvalError, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired median timing, interpreter vs binary, same
        # source; exact agreement first, then the medians.
        # Before this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(1,1000);"
               " for i=1:1000, a(i)=mod(i*37,997)-498; end"
               " s=0; for k=1:2000, a(1)=k;"
               " b=cumsum(a); s=s+b(1000); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cumsum163-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path], capture_output=True,
                                 text=True)
            self.assertEqual(bits(float(out.stdout.strip())),
                             bits(interp_value))

            def median_ms(fn, repeats=5):
                fn()
                times = []
                for _ in range(repeats):
                    start = time.perf_counter()
                    fn()
                    times.append(
                        (time.perf_counter() - start) * 1000.0)
                return statistics.median(times)

            interp_ms = median_ms(lambda: run_source(src))
            binary_ms = median_ms(
                lambda: subprocess.run([bin_path],
                                       capture_output=True))
        print(f"cumsum hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x (median of 5)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
