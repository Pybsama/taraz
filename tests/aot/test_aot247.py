#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for circshift in the AOT subset (Plan-2
step 247).

circshift was the next uncompiled simple family:
before this step `a=[1 2 3 4]; b=circshift(a,1);
r=b(1);` and its pair-K / dim / empty-K kin all
fell back to the interpreter. Now
b = circshift(a, K) / circshift(a, [kr kc]) /
circshift(a, K, dim) / circshift(a, []) with
signed integer literal K and a literal dim 1 or
2, and the scalar-source forms, compile; the name
in a scalar context compiles only when the result
is 1-by-1.

Semantics are the interpreter's
_circshift_builtin / _circshift_spec, probed
before implementation and replicated exactly: a
scalar K shifts the first non-singleton dimension
(dim 1 when none is, so a 0-by-3 shifts along
dim 2 and a 1-by-0 / 0-by-1 along dim 1), a
two-element literal K shifts rows then columns
(row or column spelling alike, as the
interpreter's ravel of the K vector has it), an
empty K is the identity copy, shifts wrap modulo
the extent and may be negative or larger than it,
the shape is preserved, empty shapes included.
Elements copy bit for bit, NaN payload, signed
zero and Inf included, in place computing aside.
A literal dim >= 3, zero or negative (the
interpreter's errors), a fractional or
non-literal K or dim, a K of three or more
elements, a pair K with a dim, an extra argument,
a matrix-literal or nested source, and complex
input stay with the interpreter.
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
class TestAotCircshift247(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: circshift copies
        # its elements bit for bit in both paths.
        # One exception, pre-existing and not this
        # step's: a NaN created by 0/0 is negative
        # in compiled code and positive in the
        # interpreter, and the copy preserves
        # whichever sign it was handed, so a NaN
        # result checks as NaN unless expected is a
        # NaN, whose sign must then match bitwise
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
        # Row vector: a scalar K shifts along dim 2.
        self.check("a=[1 2 3 4]; b=circshift(a,1);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   4123.0)
        self.check("a=[1 2 3 4]; b=circshift(a,-1);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   2341.0)
        self.check("a=[1 2 3 4]; b=circshift(a,0);"
                   " r=b(1)*1000+b(4);", 1004.0)
        # Shifts wrap modulo the extent, over-large
        # and negative alike.
        self.check("a=[1 2 3]; b=circshift(a,7);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        self.check("a=[1 2 3]; b=circshift(a,-7);"
                   " r=b(1)*100+b(2)*10+b(3);", 231.0)
        self.check("a=[1 2 3]; b=circshift(a,1000003);"
                   " r=b(1);", 3.0)
        self.check("a=[1 2 3]; b=circshift(a,+2);"
                   " r=b(1);", 2.0)
        # Column vector: a scalar K shifts dim 1.
        self.check("a=[1;2;3]; b=circshift(a,1);"
                   " r=b(1)*100+b(2)*10+b(3);", 312.0)
        # Matrix: a scalar K shifts dim 1.
        self.check("a=[1 2 3;4 5 6]; b=circshift(a,1);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 415263.0)
        # Explicit dim 1 and 2.
        self.check("a=[1 2 3;4 5 6]; b=circshift(a,1,1);"
                   " r=b(1)*10+b(6);", 43.0)
        self.check("a=[1 2 3;4 5 6]; b=circshift(a,1,2);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 361425.0)
        self.check("a=[1 2 3;4 5 6]; b=circshift(a,-1,2);"
                   " r=b(1)*10+b(3);", 23.0)
        # Pair K, row and column spelling alike:
        # rows then columns.
        self.check("a=[1 2;3 4]; b=circshift(a,[1 1]);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   4231.0)
        self.check("a=[1 2;3 4]; b=circshift(a,[1;1]);"
                   " r=b(1)*1000+b(2)*100+b(3)*10+b(4);",
                   4231.0)
        self.check("a=[1 2 3;4 5 6];"
                   " b=circshift(a,[0 1]);"
                   " r=b(1)*10+b(6);", 35.0)
        self.check("a=[1 2 3;4 5 6];"
                   " b=circshift(a,[-1 2]);"
                   " r=b(1)*10+b(6);", 51.0)
        # One-element and empty literal K.
        self.check("a=[1 2 3]; b=circshift(a,[1]);"
                   " r=b(1);", 3.0)
        self.check("a=[1 2;3 4]; b=circshift(a,[1],2);"
                   " r=b(1);", 2.0)
        self.check("a=[1 2;3 4]; b=circshift(a,[]);"
                   " r=b(1)*10+b(4);", 14.0)
        # The source array is never modified.
        self.check("a=[1 2 3]; b=circshift(a,1);"
                   " r=b(1)*10+a(1);", 31.0)
        # In place, every mode.
        self.check("a=[1 2 3]; a=circshift(a,1);"
                   " r=a(1)*10+a(3);", 32.0)
        self.check("a=[1 2;3 4]; a=circshift(a,[1 1]);"
                   " r=a(1)*10+a(4);", 41.0)
        self.check("a=[1 2;3 4]; a=circshift(a,1,2);"
                   " r=a(1)*10+a(4);", 23.0)
        self.check("a=[1 2;3 4]; a=circshift(a,[]);"
                   " r=a(1)*10+a(4);", 14.0)
        # Reassignment in a hot loop.
        self.check("a=[1 2 3;4 5 6]; s=0;"
                   " for k=1:50, b=circshift(a,[1 1]);"
                   " s=s+b(1); a=circshift(b,[-1 -1]);"
                   " end r=s;", 300.0)
        # disp of the array result.
        src = "a=[1 2 3;4 5 6]; b=circshift(a,[1 1]);" \
              " disp(b); r=b(1);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(6.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_scalar_forms(self):
        # Scalar context on an array: only a 1-by-1
        # result compiles.
        self.check("a=[7]; r=circshift(a,1)+0;", 7.0)
        self.check("a=[7]; r=circshift(a,[1 1])+0;", 7.0)
        self.check("a=[-0]; r=1/circshift(a,2,2);",
                   -math.inf)
        # Scalar source: the 1-by-1 identity copy
        # under every form, signed zero included.
        self.check("x=-5; b=circshift(x,2); r=b(1);", -5.0)
        self.check("x=-5; b=circshift(x,[1 1]); r=b(1);",
                   -5.0)
        self.check("x=-5; b=circshift(x,1,2); r=b(1);",
                   -5.0)
        self.check("x=-5; b=circshift(x,[]); r=b(1);", -5.0)
        self.check("x=-0; b=circshift(x,3); r=1/b(1);",
                   -math.inf)
        self.check("x=1e308; b=circshift(x,-2); r=b(1);",
                   1e308)
        self.check("x=5; r=circshift(x,1)+1;", 6.0)
        # A copied NaN keeps its own sign and payload
        # (pinned relative to the compiled seed: the
        # interpreter's 0/0 NaN has the other sign).
        for seed, done in (
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[1 -(0/0)]; b=circshift(a,1); r=b(1);"),
                ("a=[1;-(0/0)]; r=a(2);",
                 "a=[1;-(0/0)]; b=circshift(a,1); r=b(1);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); b=circshift(x,2); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)

    def test_nan_inf_signed_zero(self):
        # Special values move to their shifted
        # positions, bit for bit: -0 stays -0, the
        # subnormal keeps its magnitude, Inf its sign.
        self.check("a=[-0 1/0;-1/0 5e-324];"
                   " b=circshift(a,1,2); r=1/b(3);",
                   -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324];"
                   " b=circshift(a,1); r=1/b(2);",
                   -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324];"
                   " b=circshift(a,[1 1]); r=b(1);",
                   5e-324)
        self.check("a=[1e308 -1e308]; b=circshift(a,1);"
                   " r=b(1);", -1e308)
        self.check("a=[0 -0]; b=circshift(a,1);"
                   " r=1/b(1);", -math.inf)
        self.check("a=[0 -0]; b=circshift(a,1);"
                   " r=1/b(2);", math.inf)

    def test_empty_shapes(self):
        # Shape preserved, every empty shape, every
        # form.
        forms = ("circshift(a,1)", "circshift(a,-1)",
                 "circshift(a,1,1)", "circshift(a,1,2)",
                 "circshift(a,[1 1])", "circshift(a,[])")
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
        # all sixteen circshift spellings. Values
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
            " if d==0, b=circshift(a,1);"
            " elseif d==1, b=circshift(a,-1);"
            " elseif d==2, b=circshift(a,2);"
            " elseif d==3, b=circshift(a,0);"
            " elseif d==4, b=circshift(a,7);"
            " elseif d==5, b=circshift(a,-7);"
            " elseif d==6, b=circshift(a,1,1);"
            " elseif d==7, b=circshift(a,-2,2);"
            " elseif d==8, b=circshift(a,[1 1]);"
            " elseif d==9, b=circshift(a,[1;-1]);"
            " elseif d==10, b=circshift(a,[-2 3]);"
            " elseif d==11, b=circshift(a,[]);"
            " elseif d==12, b=circshift(a,[5]);"
            " elseif d==13, b=circshift(a,1000003);"
            " elseif d==14, b=circshift(a,[0 2]);"
            " else b=circshift(a,3,2); end"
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
        # A user function named circshift is the
        # local function, in both paths; an array
        # named circshift is indexing.
        self.check("r=circshift(3);\n"
                   "function y=circshift(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("circshift=[7 8]; r=circshift(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 4]; b=circshift(a,1); y=b(1);"
                   "\nend\n", 4.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal K / dim.
        self.check("a=[1 2 3]; k=1; b=circshift(a,k);"
                   " r=b(1);", 3.0, path="interpreter")
        self.check("a=[1 2;3 4]; d=2;"
                   " b=circshift(a,1,d); r=b(1);",
                   2.0, path="interpreter")
        # An over-large literal K stays with the
        # interpreter, whose result stands.
        self.check("a=[1 2 3]; b=circshift(a,1e20);"
                   " r=b(1);", 3.0, path="interpreter")
        # A matrix-literal or nested source is not
        # an array variable.
        self.check("b=circshift([1 2 3],1); r=b(1);", 3.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=circshift(a',1);"
                   " r=b(1);", 2.0, path="interpreter")
        # Scalar context with an array result:
        # runtime fallback, the interpreter's array
        # stands.
        self.check("a=[1 2]; r=circshift(a,1)+1;", 3.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=circshift(a,1); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, run_source(
            "a=[3+4i 0]; b=circshift(a,1); r=b(1);"
        ).env["r"].ravel()[0])

    def test_errors_stand(self):
        # A dim >= 3, zero or negative, a fractional
        # K or dim, a K of three or more, a pair or
        # empty K with a dim, an extra argument, a
        # missing K and a NaN/Inf K are interpreter
        # errors; the compiled path must fall back
        # and reproduce them, never answer silently.
        for src in ("a=[1 2;3 4]; b=circshift(a,1,3);"
                    " r=b(1);",
                    "a=[1 2;3 4]; b=circshift(a,1,0);"
                    " r=b(1);",
                    "a=[1 2;3 4]; b=circshift(a,1,-1);"
                    " r=b(1);",
                    "a=[1 2 3]; b=circshift(a,1.5);"
                    " r=b(1);",
                    "a=[1 2;3 4]; b=circshift(a,1,1.5);"
                    " r=b(1);",
                    "a=[1 2;3 4];"
                    " b=circshift(a,[1 1 1]); r=b(1);",
                    "a=[1 2;3 4];"
                    " b=circshift(a,[1 2;3 4]); r=b(1);",
                    "a=[1 2;3 4];"
                    " b=circshift(a,[0 1],2); r=b(1);",
                    "a=[1 2;3 4]; b=circshift(a,[],2);"
                    " r=b(1);",
                    "a=[1 2 3]; b=circshift(a,1,2,3);"
                    " r=b(1);",
                    "a=[1 2 3]; b=circshift(a); r=b(1);",
                    "b=circshift(); r=1;",
                    "a=[1 2 3]; b=circshift(a,0/0);"
                    " r=b(1);",
                    "a=[1 2 3]; b=circshift(a,1/0);"
                    " r=b(1);",
                    "a=[1 2;3 4];"
                    " b=circshift(a,[1.5 1]); r=b(1);"):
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
               " b=circshift(a,[3 -2]);"
               " s=s+b(1)+b(1200); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-circshift247-") as td:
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
        print(f"circshift hot loop: interpreter"
              f" {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
