#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for flip/fliplr/flipud/flipdim/rot90 in
the AOT subset (Plan-2 step 239).

The permutation family was the next uncompiled
simple family: before this step
`a=[1 2 3]; b=flip(a); r=b(1);` and its
fliplr/flipud/flipdim/rot90 kin all fell back to
the interpreter. Now b = flip(a) / flip(a, dim)
/ fliplr(a) / flipud(a) / flipdim(a, dim) /
rot90(a[, k]) with a literal integer dim >= 1
and a signed integer literal k, and the
scalar-source forms, compile; the names in a
scalar context compile only when the result is
1-by-1.

Semantics are the interpreter's _compat_builtin
/ _af40_flipdim, probed before implementation
and replicated exactly: flip without a dimension
reverses the first non-singleton dimension (dim
1 when none is, so a 0-by-3 flips along dim 2
and a 1-by-0 / 0-by-1 along dim 1), flipud is
dim 1, fliplr dim 2, a literal dim >= 3 is the
identity copy (the interpreter's dim > ndim
branch), rot90 turns counter-clockwise k times
with k taken modulo 4, odd k swapping the shape,
empty shapes included (rot90 of 0-by-3 is
3-by-0). Elements copy bit for bit, NaN payload,
signed zero and Inf included, in place computing
aside. A fractional dimension or k (the
interpreter truncates flip/rot90's and errors on
flipdim's), a zero or negative dimension, a
non-literal dimension or k, an extra argument
the interpreter ignores, a matrix-literal or
nested argument, and complex input stay with the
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
from mr import run_source

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotFlip239(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: a permutation copies
        # its elements bit for bit in both paths. One
        # exception, pre-existing and not this step's:
        # a NaN created by 0/0 is negative in compiled
        # code and positive in the interpreter, and the
        # copy preserves whichever sign it was handed,
        # so a NaN result checks as NaN unless expected
        # is a NaN, whose sign must then match bitwise
        # (pinned relative to a compiled seed below).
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
        # Row vector: flip's default dimension is 2.
        self.check("a=[1 2 3]; b=flip(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 321.0)
        self.check("a=[1;2;3]; b=flip(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 321.0)
        # Matrix: flip's default dimension is 1.
        self.check("a=[1 2 3;4 5 6]; b=flip(a);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 415263.0)
        self.check("a=[1 2 3;4 5 6]; b=flip(a,1);"
                   " r=b(1)*10+b(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; b=flip(a,2);"
                   " r=b(1)*10+b(6);", 34.0)
        self.check("a=[1 2 3;4 5 6]; b=flipud(a);"
                   " r=b(1)*10+b(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; b=fliplr(a);"
                   " r=b(1)*10+b(6);", 34.0)
        self.check("a=[1 2 3;4 5 6]; b=flipdim(a,1);"
                   " r=b(1)*10+b(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; b=flipdim(a,2);"
                   " r=b(1)*10+b(6);", 34.0)
        # A literal dim >= 3 is the identity copy.
        self.check("a=[1 2;3 4]; b=flip(a,3);"
                   " r=b(1)*10+b(4);", 14.0)
        self.check("a=[1 2;3 4]; b=flip(a,100);"
                   " r=b(1)*10+b(4);", 14.0)
        self.check("a=[1 2;3 4]; b=flipdim(a,3);"
                   " r=b(1)*10+b(4);", 14.0)
        # rot90: counter-clockwise, k modulo 4, odd k
        # swapping the shape.
        self.check("a=[1 2 3;4 5 6]; b=rot90(a);"
                   " r=size(b,1)*1000+size(b,2)*100"
                   "+b(1)*10+b(6);", 3234.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,0);"
                   " r=size(b,1)*1000+size(b,2)*100"
                   "+b(1)*10+b(6);", 2316.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,1);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 321654.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,2);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 635241.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,3);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 456123.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,-1);"
                   " r=b(1)*10+b(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,5);"
                   " r=b(1)*10+b(6);", 34.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,-4);"
                   " r=b(1)*10+b(6);", 16.0)
        self.check("a=[1 2 3;4 5 6]; b=rot90(a,+2);"
                   " r=b(1)*10+b(6);", 61.0)
        # The source array is never modified.
        self.check("a=[1 2 3]; b=flip(a);"
                   " r=b(1)*10+a(1);", 31.0)
        # In place, every mode, shape swap included.
        self.check("a=[1 2 3]; a=flip(a);"
                   " r=a(1)*10+a(3);", 31.0)
        self.check("a=[1 2 3;4 5 6]; a=flipud(a);"
                   " r=a(1)*10+a(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; a=fliplr(a);"
                   " r=a(1)*10+a(6);", 34.0)
        self.check("a=[1 2 3;4 5 6]; a=rot90(a);"
                   " r=size(a,1)*100+size(a,2)*10+a(1);",
                   323.0)
        self.check("a=[1 2 3;4 5 6]; a=rot90(a,2);"
                   " r=a(1)*10+a(6);", 61.0)
        self.check("a=[1 2;3 4]; a=flip(a,3);"
                   " r=a(1)*10+a(4);", 14.0)
        # Reassignment in a hot loop, alternating
        # shapes through rot90.
        self.check("a=[1 2 3;4 5 6]; s=0;"
                   " for k=1:50, b=rot90(a);"
                   " s=s+b(1); a=rot90(b,3); end r=s;",
                   150.0)
        # disp of the array result.
        src = "a=[1 2 3;4 5 6]; b=rot90(a); disp(b);" \
              " r=b(1);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(3.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        # Scalar context on an array: only a 1-by-1
        # result compiles.
        self.check("a=[7]; r=flip(a)+0;", 7.0)
        self.check("a=[7]; r=rot90(a,3)+0;", 7.0)
        self.check("a=[-0]; r=1/fliplr(a);", -math.inf)
        # Scalar source: the 1-by-1 identity copy
        # under every form, signed zero included.
        self.check("x=-5; b=flip(x); r=b(1);", -5.0)
        self.check("x=-5; b=flip(x,2); r=b(1);", -5.0)
        self.check("x=-5; b=fliplr(x); r=b(1);", -5.0)
        self.check("x=-5; b=flipud(x); r=b(1);", -5.0)
        self.check("x=-5; b=flipdim(x,3); r=b(1);", -5.0)
        self.check("x=-5; b=rot90(x,-1); r=b(1);", -5.0)
        self.check("x=-0; b=flip(x); r=1/b(1);", -math.inf)
        self.check("x=1e308; b=rot90(x); r=b(1);", 1e308)
        self.check("x=5; r=flip(x)+1;", 6.0)
        self.check("x=5; r=rot90(x,3)+1;", 6.0)
        # A copied NaN keeps its own sign and payload
        # (pinned relative to the compiled seed: the
        # interpreter's 0/0 NaN has the other sign).
        for seed, done in (
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=fliplr(a); r=b(2);"),
                ("a=[1;-(0/0)]; r=a(2);",
                 "a=[1;-(0/0)]; b=flipud(a); r=b(1);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); b=rot90(x); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)

    def test_nan_inf_signed_zero(self):
        # Special values move to their permuted
        # positions, bit for bit: -0 stays -0, the
        # subnormal keeps its magnitude, Inf its sign.
        self.check("a=[-0 1/0;-1/0 5e-324]; b=fliplr(a);"
                   " r=1/b(3);", -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=flipud(a);"
                   " r=1/b(2);", -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=rot90(a);"
                   " r=1/b(2);", -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=rot90(a,2);"
                   " r=b(1);", 5e-324)
        self.check("a=[1e308 -1e308]; b=flip(a);"
                   " r=b(1);", -1e308)
        self.check("a=[0 -0]; b=flip(a); r=1/b(1);",
                   -math.inf)
        self.check("a=[0 -0]; b=flip(a); r=1/b(2);",
                   math.inf)

    def test_empty_shapes(self):
        # Shape preserved (rot90's odd k swapping
        # it), every empty shape, every form.
        forms = ("flip(a)", "flip(a,1)", "flip(a,2)",
                 "flip(a,3)", "fliplr(a)", "flipud(a)",
                 "flipdim(a,1)", "flipdim(a,2)",
                 "rot90(a)", "rot90(a,0)", "rot90(a,2)",
                 "rot90(a,3)", "rot90(a,-1)")
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in forms:
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10"
                       "+size(b,2);")
                self.check(src, float(
                    run_source(src).env["r"].ravel()[0]))

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # shapes cycle through row/column/matrix
        # extents (1-by-1 included), the form cycles
        # all sixteen flip/rot90 spellings. Values
        # are v*2^e with v in -4..4;
        # Inf/-Inf/NaN/-(NaN)/-0/0 injected. The
        # result shape and every result element are
        # folded into two modular hashes by an exact
        # code: sign, exponent and the 53-bit
        # significand extracted by exact
        # power-of-two scaling, so a one-position or
        # one-bit difference anywhere in the 4000
        # permutations changes the hash. Equal hashes
        # and equal disp output against the
        # interpreter. (The NaN code is sign-blind;
        # the copied NaN's sign is pinned bitwise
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
            " if d==0, b=flip(a);"
            " elseif d==1, b=flip(a,1);"
            " elseif d==2, b=flip(a,2);"
            " elseif d==3, b=flip(a,3);"
            " elseif d==4, b=fliplr(a);"
            " elseif d==5, b=flipud(a);"
            " elseif d==6, b=flipdim(a,1);"
            " elseif d==7, b=flipdim(a,2);"
            " elseif d==8, b=flipdim(a,5);"
            " elseif d==9, b=rot90(a);"
            " elseif d==10, b=rot90(a,0);"
            " elseif d==11, b=rot90(a,1);"
            " elseif d==12, b=rot90(a,2);"
            " elseif d==13, b=rot90(a,3);"
            " elseif d==14, b=rot90(a,-1);"
            " else b=rot90(a,5); end"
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

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named flip is the local
        # function, in both paths; an array named
        # flip is indexing.
        self.check("r=flip(3);\nfunction y=flip(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("flip=[7 8]; r=flip(2);", 8.0)
        self.check("rot90=[7 8]; r=rot90(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 4]; b=flip(a); y=b(1);\nend\n",
                   4.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal dimension / k.
        self.check("a=[1 2;3 4]; d=1; b=flip(a,d);"
                   " r=b(1);", path="interpreter")
        self.check("a=[1 2;3 4]; d=1; b=rot90(a,d);"
                   " r=b(1);", path="interpreter")
        # Fractional dimension / k: the interpreter
        # truncates flip/rot90's.
        self.check("a=[1 2;3 4]; b=flip(a,1.9); r=b(1);",
                   3.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=rot90(a,1.9); r=b(1);",
                   2.0, path="interpreter")
        # An extra argument the interpreter ignores.
        self.check("a=[1 2;3 4]; b=fliplr(a,99); r=b(1);",
                   2.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=flip(a,1,2); r=b(1);",
                   3.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=rot90(a,1,2); r=b(1);",
                   2.0, path="interpreter")
        # A matrix-literal or nested argument is not
        # an array variable.
        self.check("b=flip([1 2 3]); r=b(1);", 3.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=flip(a'); r=b(1);",
                   2.0, path="interpreter")
        # Scalar context with an array result:
        # runtime fallback, the interpreter's array
        # stands.
        self.check("a=[1 2]; r=flip(a)+1;", 3.0,
                   path="interpreter")
        self.check("a=[1 2]; r=rot90(a)+1;", 3.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=flip(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, run_source(
            "a=[3+4i 0]; b=flip(a); r=b(1);"
        ).env["r"].ravel()[0])

    def test_errors_stand(self):
        # A zero or negative dimension, flipdim's
        # fractional dimension and missing dimension,
        # no argument, and a NaN/Inf dimension are
        # interpreter errors; the compiled path must
        # fall back and reproduce them, never answer
        # silently.
        for src in ("a=[1 2;3 4]; b=flip(a,0); r=b(1);",
                    "a=[1 2;3 4]; b=flip(a,-1); r=b(1);",
                    "a=[1 2;3 4]; b=flip(a,0.5); r=b(1);",
                    "a=[1 2;3 4]; b=flipdim(a,1.5);"
                    " r=b(1);",
                    "a=[1 2;3 4]; b=flipdim(a); r=b(1);",
                    "b=flip(); r=1;",
                    "b=rot90(); r=1;",
                    "a=[1 2;3 4]; b=flip(a,0/0); r=b(1);",
                    "a=[1 2;3 4]; b=rot90(a,1/0);"
                    " r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first, then the medians. Before
        # this step the source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(30,40);"
               " for i=1:1200, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:10000, a(1)=k/10000;"
               " b=rot90(a); s=s+b(1)+b(1200); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-flip239-") as td:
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
        print(f"rot90 hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
