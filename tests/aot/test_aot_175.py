#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sort in the AOT subset (Plan-2 step 175).

Before this step `a=[3 1 2]; b=sort(a);` fell back
("call sort"): cumsum/cumprod/diff compiled (steps
163/167/171), the sort did not. Now b = sort(a) /
sort(a,dim) / sort(a,dim,'descend') and kin, with a
literal dimension and exact 'ascend'/'descend' flags
in any position after the array, and b = sort(x[, ...])
on a scalar, compile; sort(a, ...) in a scalar context
compiles only when the result is 1-by-1, and scalar
sort(x, ...) is x.

Semantics are the interpreter's _sort_builtin, probed
before implementation and replicated exactly: a stable
order in both directions (its fast path is NumPy's
stable argsort, its NaN path a stable key sort), so
equal values keep their original order -- a +0/-0 pair
and signed NaNs keep their input order and bits, which
an unstable qsort would scramble, hence the stable
mergesort in the C helper. NaN sits last ascending
and first descending; the no-dimension form works
along the first non-singleton dimension; a literal
dim >= 3 is the identity copy. 'MissingPlacement' /
'ComparisonMethod' pairs, case/space flag variants, a
non-literal, zero, negative or fractional dimension, a
doubled dimension, a matrix-literal or nested
argument, the two-output [b,i] = sort(a) index form,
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

CC = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotSort175(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: sorting copies elements
        # untouched, so every result bit is an input bit
        # in both paths. One exception, pre-existing and
        # not sort's: a NaN created by 0/0 is negative in
        # compiled code and positive in the interpreter,
        # so a propagated NaN's sign differs end to end
        # even though sort preserves its operand's sign
        # (pinned separately below). A NaN result
        # therefore checks as NaN, unless expected is
        # -nan, whose sign must match bitwise.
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
        self.check("a=[3 1 2]; b=sort(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 123.0)
        # Column vector: default dimension is 1.
        self.check("a=[3;1;2]; b=sort(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 123.0)
        # Matrix: default dimension is 1 (down columns).
        self.check("a=[3 1;2 4]; b=sort(a);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   2314.0)
        self.check("a=[3 1;2 4]; b=sort(a,1);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   2314.0)
        self.check("a=[3 1;2 4]; b=sort(a,2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   1234.0)
        # Descending, flag after or before the dimension,
        # repeated flags (the later one wins), as the
        # interpreter's _sort_options accepts them.
        self.check("a=[3 1 2]; b=sort(a,'descend');"
                   " r=b(1)*100+b(2)*10+b(3);", 321.0)
        self.check("a=[3 1 2]; b=sort(a,'ascend');"
                   " r=b(1)*100+b(2)*10+b(3);", 123.0)
        self.check("a=[3 1;2 4]; b=sort(a,2,'descend');"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3412.0)
        self.check("a=[3 1;2 4]; b=sort(a,'descend',2);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3412.0)
        self.check("a=[3 1;2 4]; b=sort(a,1,'descend');"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   3241.0)
        self.check("a=[2 1]; b=sort(a,'ascend','descend');"
                   " r=b(1);", 2.0)
        self.check("a=[2 1];"
                   " b=sort(a,'descend',2,'ascend'); r=b(1);",
                   1.0)
        # A literal dim >= 3 is the identity copy.
        self.check("a=[2 1]; b=sort(a,3); r=b(1)*10+b(2);",
                   21.0)
        self.check("a=[2 1]; b=sort(a,99,'descend');"
                   " r=b(1)*10+b(2);", 21.0)
        # The source array is never modified.
        self.check("a=[3 1 2]; b=sort(a);"
                   " r=b(3)*10+a(1);", 33.0)
        # In place, both dimensions and descending.
        self.check("a=[3 1;2 4]; a=sort(a,1);"
                   " r=a(1)*1000+a(2)*100+a(3)*10+a(4);",
                   2314.0)
        self.check("a=[3 1;2 4]; a=sort(a,2,'descend');"
                   " r=a(1)*1000+a(2)*100+a(3)*10+a(4);",
                   3412.0)
        self.check("a=[3 1 2]; a=sort(a);"
                   " r=a(1)*100+a(2)*10+a(3);", 123.0)
        # Reassignment in a hot loop.
        self.check("a=[3 1;2 4]; s=0;"
                   " for k=1:50, b=sort(a,2); s=s+b(4); end"
                   " r=s;", 200.0)
        # disp of the array result.
        src = "a=[3 1;2 4]; b=sort(a,2); disp(b); r=b(4);"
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
        # result compiles (a bare r=sort(a) is the array
        # assignment form, as with cumprod).
        self.check("a=[5]; r=sort(a)+0;", 5.0)
        self.check("a=[-0]; r=1/sort(a,2,'descend');",
                   -math.inf)
        # Scalar sort(x, ...) is x itself, -0 included.
        self.check("r=sort(5);", 5.0)
        self.check("x=-0; r=1/sort(x,'descend');", -math.inf)
        self.check("x=7; r=sort(x,99)+0;", 7.0)
        # Assignment from a scalar: the 1-by-1 copy.
        self.check("x=5; b=sort(x); r=b(1);", 5.0)
        self.check("x=-0; b=sort(x,'descend',3);"
                   " r=1/b(1);", -math.inf)

    def test_stability_signed_zero_nan(self):
        # Equal values keep their original order in both
        # directions: a +0/-0 pair is the observable tie.
        self.check("a=[0 -0]; b=sort(a); r=1/b(1);",
                   math.inf)
        self.check("a=[-0 0]; b=sort(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[0 -0]; b=sort(a,'descend');"
                   " r=1/b(1);", math.inf)
        self.check("a=[-0 0]; b=sort(a,'descend');"
                   " r=1/b(1);", -math.inf)
        # The tie order survives among other values.
        self.check("a=[1 -0 -1 0]; b=sort(a); r=1/b(2);",
                   -math.inf)
        self.check("a=[1 -0 -1 0]; b=sort(a); r=1/b(3);",
                   math.inf)
        self.check("a=[1 0 -1 -0]; b=sort(a,'descend');"
                   " r=1/b(2);", math.inf)
        self.check("a=[1 0 -1 -0]; b=sort(a,'descend');"
                   " r=1/b(3);", -math.inf)
        # NaN last ascending, first descending; Inf at
        # the finite ends.
        self.check("a=[0/0 1 -1/0 1/0]; b=sort(a);"
                   " r=(b(4)~=b(4))*10+(b(1)==-1/0);", 11.0)
        self.check("a=[0/0 1 -1/0 1/0];"
                   " b=sort(a,'descend');"
                   " r=(b(1)~=b(1))*10+(b(4)==-1/0);", 11.0)
        # A signed NaN keeps its sign through the sort,
        # and two NaNs keep their input order, relative
        # to the operands' own signs in the compiled
        # program (see check() on 0/0 creation).
        for seed, done in (
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=sort(a); r=b(2);"),
                ("a=[1 -(0/0)]; r=a(2);",
                 "a=[1 -(0/0)]; b=sort(a,'descend');"
                 " r=b(1);"),
                ("a=[-(0/0) 0/0 1]; r=a(1);",
                 "a=[-(0/0) 0/0 1]; b=sort(a); r=b(2);"),
                ("a=[-(0/0) 0/0 1]; r=a(2);",
                 "a=[-(0/0) 0/0 1]; b=sort(a); r=b(3);"),
                ("a=[0/0 -(0/0) 1]; r=a(2);",
                 "a=[0/0 -(0/0) 1]; b=sort(a,'descend');"
                 " r=b(2);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)
        # Extreme magnitudes order without arithmetic.
        self.check("a=[1e308 -1e308 2^(-1074) 0];"
                   " b=sort(a); r=b(3)/2^(-1074);", 1.0)
        self.check("a=[1e308 -1e308 2^(-1074) 0];"
                   " b=sort(a,'descend'); r=b(1)/1e308;", 1.0)

    def test_empty_shapes(self):
        # Shape preserved exactly, every empty shape and
        # both directions/dimensions.
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in ("sort(a)", "sort(a,1)",
                         "sort(a,2,'descend')", "sort(a,3)"):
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
        # dim 1/2, descending, flag-before-dim and the
        # dim-3 identity. Values are v*2^e with v in
        # -4..4, so ties -- the stability witness -- are
        # frequent; Inf/-Inf/NaN/-(NaN)/-0/0 injected.
        # The result shape and every result element are
        # folded into two modular hashes by an exact
        # code: sign, exponent and the 53-bit significand
        # extracted by exact power-of-two scaling, so a
        # one-ulp or one-position difference anywhere in
        # the 4000 sorts changes the hash. Equal hashes
        # and equal disp output against the interpreter.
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
            " d=mod(c,8);"
            " if d==0, b=sort(a);"
            " elseif d==1, b=sort(a,1);"
            " elseif d==2, b=sort(a,2);"
            " elseif d==3, b=sort(a,'descend');"
            " elseif d==4, b=sort(a,1,'descend');"
            " elseif d==5, b=sort(a,2,'descend');"
            " elseif d==6, b=sort(a,'descend',2);"
            " else b=sort(a,3); end"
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
        # ascending and descending, a 700-by-3 matrix
        # down its columns, a 3-by-700 matrix across its
        # rows descending, and a 5000 row with
        # Inf/NaN/-0/+0 injected. Values (mod 101)/7 keep
        # ties frequent at length, so the stable order is
        # exercised, not just the values.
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
            " b=sort(a);" + fold +
            " b=sort(a,'descend');" + fold +
            " m=zeros(700,3);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " m(k)=(mod(s,101)-50)/7; end"
            " b=sort(m,1);" + fold +
            " w=zeros(3,700);"
            " for k=1:2100"
            " s=mod(s*48271,2147483647);"
            " w(k)=(mod(s,101)-50)/7; end"
            " b=sort(w,2,'descend');" + fold +
            " a(2500)=1/0; a(2501)=0/0; a(4000)=-0;"
            " a(4001)=0; a(4002)=-(0/0);"
            " b=sort(a);" + fold +
            " b=sort(a,'descend');" + fold +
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
        # A user function named sort is the local
        # function, in both paths; an array named sort
        # is indexing.
        self.check("r=sort(3);\nfunction y=sort(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("sort=[7 8]; r=sort(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(10);\nfunction y=f(x)\n"
                   " a=[x x+9 x+1]; b=sort(a); y=b(2);\nend\n",
                   11.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dimension.
        self.check("a=[3 1 2]; d=2; b=sort(a,d); r=b(2);",
                   2.0, path="interpreter")
        # Name-value pairs keep the interpreter's answer.
        self.check("a=[0/0 1];"
                   " b=sort(a,'MissingPlacement','first');"
                   " r=b(1)~=b(1);", 1.0, path="interpreter")
        self.check("a=[3 1 2];"
                   " b=sort(a,'ComparisonMethod','abs');"
                   " r=b(2);", 2.0, path="interpreter")
        # Case/space flag variants the interpreter
        # normalises itself.
        self.check("a=[3 1 2]; b=sort(a,'DESCEND'); r=b(1);",
                   3.0, path="interpreter")
        self.check("a=[3 1 2]; b=sort(a,' descend ');"
                   " r=b(1);", 3.0, path="interpreter")
        # A matrix-literal or nested argument is not an
        # array variable.
        self.check("b=sort([3 1 2]); r=b(2);", 2.0,
                   path="interpreter")
        self.check("a=[3 1 2]; b=sort(sort(a)); r=b(2);",
                   2.0, path="interpreter")
        # The two-output index form.
        self.check("a=[3 1 2]; [b,i]=sort(a); r=i(1)*10+b(1);",
                   21.0, path="interpreter")
        # Scalar context with an array result: runtime
        # fallback, the interpreter's array stands.
        self.check("a=[3 1;2 4]; r=sort(a,2)+1;", 2.0,
                   path="interpreter")
        self.check("a=[3 1 2]; r=sort(a)+1;", 2.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[2+1i 1]; b=sort(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 1 + 0j)

    def test_errors_stand(self):
        # A zero, negative or fractional dimension, a
        # doubled dimension, sort(a,[]), an unknown flag
        # and no argument are interpreter errors; the
        # compiled path must fall back and reproduce
        # them, never answer silently.
        for src in ("a=[2 1]; b=sort(a,0); r=b(1);",
                    "a=[2 1]; b=sort(a,-1); r=b(1);",
                    "a=[2 1]; b=sort(a,1.5); r=b(1);",
                    "a=[2 1]; b=sort(a,1,2); r=b(1);",
                    "a=[2 1]; b=sort(a,[]); r=b(1);",
                    "a=[2 1]; b=sort(a,'x'); r=b(1);",
                    "b=sort(); r=1;"):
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
               " for i=1:1000, a(i)=mod(i*7919,1000)/1000; end"
               " s=0; for k=1:2000, a(1)=k/10000;"
               " b=sort(a); s=s+b(500)+b(1000); end r=s;")
        interp_value = float(run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sort175-") as td:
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
        print(f"sort hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
