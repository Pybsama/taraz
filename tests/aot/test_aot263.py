#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for tril/triu in the AOT subset
(Plan-2 step 263).

The triangular family was the next uncompiled
simple family: flip/fliplr/rot90 (step 239),
any/all with dim (step 143) and cumprod
(step 167) already compile, while
`a=[1 2;3 4]; b=tril(a); r=b(2);` and its
triu kin fell back to the interpreter. Now
b = tril(a[, k]) / triu(a[, k]) with a signed
integer literal k, and the scalar-source
forms, compile; the names in a scalar context
compile only when the result is 1-by-1.

Semantics are the interpreter's tril/triu
(np.tril/np.triu), probed before
implementation and replicated exactly: the
shape is preserved, empty shapes included,
tril keeps column minus row <= k and triu
column minus row >= k, k defaulting to 0 and
allowed past either extent (tril(a, 99) is
the identity copy, triu(a, 99) all zeros).
Kept elements copy bit for bit, NaN payload,
signed zero and Inf included; masked
elements are +0 whatever they held, NaN
included. A scalar source is itself when the
diagonal test keeps it (tril k >= 0, triu
k <= 0) and +0 otherwise. A fractional k
(the interpreter truncates it), a
non-literal or over-large k, an extra
argument the interpreter ignores, a
matrix-literal or nested argument, and
complex input stay with the interpreter.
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
class TestAotTri263(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise, not closeness: kept elements
        # copy bit for bit and masked elements are
        # +0 in both paths. One exception,
        # pre-existing and not this step's: a NaN
        # created by 0/0 is negative in compiled
        # code and positive in the interpreter,
        # and a kept copy preserves whichever sign
        # it was handed, so a NaN result checks as
        # NaN unless expected is a NaN, whose sign
        # must then match bitwise (pinned relative
        # to a compiled seed below).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None and math.isnan(expected):
                self.assertEqual(bits(value), bits(expected),
                                 src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_matrix_forms(self):
        # tril keeps on/below the diagonal, triu
        # on/above; k shifts the diagonal.
        self.check("a=[1 2 3;4 5 6]; b=tril(a);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 140500.0)
        self.check("a=[1 2 3;4 5 6]; b=triu(a);"
                   " r=b(1)*100000+b(2)*10000+b(3)*1000"
                   "+b(4)*100+b(5)*10+b(6);", 102536.0)
        self.check("a=[1 2 3;4 5 6]; b=tril(a,1);"
                   " r=b(3)*10+b(6);", 26.0)
        self.check("a=[1 2 3;4 5 6]; b=tril(a,-1);"
                   " r=b(1)*10+b(2);", 4.0)
        self.check("a=[1 2 3;4 5 6]; b=triu(a,1);"
                   " r=b(1)*10+b(3);", 2.0)
        self.check("a=[1 2 3;4 5 6]; b=triu(a,-1);"
                   " r=b(2)*10+b(4);", 45.0)
        self.check("a=[1 2 3;4 5 6]; b=tril(a,+2);"
                   " r=b(6);", 6.0)
        self.check("a=[1 2 3;4 5 6]; b=triu(a,-2);"
                   " r=b(2);", 4.0)
        # k past either extent: identity copy or
        # all zeros.
        self.check("a=[1 2;3 4]; b=tril(a,99);"
                   " r=b(1)*10+b(3);", 12.0)
        self.check("a=[1 2;3 4]; b=triu(a,-99);"
                   " r=b(1)*10+b(3);", 12.0)
        self.check("a=[1 2;3 4]; b=tril(a,-99);"
                   " r=b(1)+b(2)+b(3)+b(4);", 0.0)
        self.check("a=[1 2;3 4]; b=triu(a,99);"
                   " r=b(1)+b(2)+b(3)+b(4);", 0.0)
        # Row and column vectors.
        self.check("a=[1 2 3]; b=tril(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 100.0)
        self.check("a=[1 2 3]; b=triu(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 123.0)
        self.check("a=[1;2;3]; b=tril(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 123.0)
        self.check("a=[1;2;3]; b=triu(a);"
                   " r=b(1)*100+b(2)*10+b(3);", 100.0)
        # The source array is never modified.
        self.check("a=[1 2;3 4]; b=tril(a);"
                   " r=b(3)*10+a(3);", 2.0)
        # In place, both names, k included.
        self.check("a=[1 2;3 4]; a=tril(a);"
                   " r=a(1)*10+a(3);", 10.0)
        self.check("a=[1 2;3 4]; a=triu(a,1);"
                   " r=a(1)*10+a(3);", 2.0)
        self.check("a=[1 2 3;4 5 6]; s=0;"
                   " for k=1:50, b=tril(a);"
                   " s=s+b(2); a=triu(a,-1); end r=s;",
                   200.0)
        # disp of the array result.
        src = "a=[1 2 3;4 5 6]; b=tril(a); disp(b);" \
              " r=b(2);"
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
        # result compiles, and the diagonal test
        # still applies to the lone element.
        self.check("a=[7]; r=tril(a)+0;", 7.0)
        self.check("a=[7]; r=tril(a,-1)+0;", 0.0)
        self.check("a=[7]; r=triu(a,1)+0;", 0.0)
        self.check("a=[-0]; r=1/triu(a);", -math.inf)
        self.check("a=[-0]; r=1/tril(a,-1);", math.inf)
        # Scalar source: itself when kept, +0 when
        # masked, signed zero included.
        self.check("x=-5; b=tril(x); r=b(1);", -5.0)
        self.check("x=-5; b=tril(x,-1); r=b(1);", 0.0)
        self.check("x=-5; b=triu(x); r=b(1);", -5.0)
        self.check("x=-5; b=triu(x,1); r=b(1);", 0.0)
        self.check("x=-0; b=tril(x); r=1/b(1);", -math.inf)
        self.check("x=-0; b=triu(x,2); r=1/b(1);", math.inf)
        self.check("x=5; r=tril(x)+1;", 6.0)
        self.check("x=5; r=triu(x,1)+1;", 1.0)
        # A kept NaN keeps its own sign and payload
        # (pinned relative to the compiled seed: the
        # interpreter's 0/0 NaN has the other sign);
        # a masked NaN is +0.
        for seed, done in (
                ("a=[-(0/0) 1]; r=a(1);",
                 "a=[-(0/0) 1]; b=tril(a); r=b(1);"),
                ("a=[1;-(0/0)]; r=a(2);",
                 "a=[1;-(0/0)]; b=triu(a,-1); r=b(2);"),
                ("x=-(0/0); r=x;",
                 "x=-(0/0); b=tril(x); r=b(1);")):
            seed_v, seed_p = run_aot(seed, "r")
            done_v, done_p = run_aot(done, "r")
            self.assertEqual((seed_p, done_p),
                             ("compiled", "compiled"))
            self.assertEqual(bits(done_v), bits(seed_v), done)
        self.check("x=0/0; b=tril(x,-1); r=1/b(1);",
                   math.inf)

    def test_nan_inf_signed_zero(self):
        # Kept special values stand bit for bit;
        # masked ones are +0, NaN and -0 included.
        self.check("a=[-0 1/0;-1/0 5e-324]; b=tril(a);"
                   " r=1/b(1);", -math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=tril(a);"
                   " r=1/b(3);", math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=triu(a);"
                   " r=1/b(2);", math.inf)
        self.check("a=[-0 1/0;-1/0 5e-324]; b=triu(a);"
                   " r=b(3);", math.inf)
        self.check("a=[0/0 2;3 4]; b=triu(a,1);"
                   " r=1/b(1);", math.inf)
        self.check("a=[1e308 -1e308]; b=triu(a);"
                   " r=b(2);", -1e308)

    def test_empty_shapes(self):
        # Shape preserved, every empty shape,
        # every form.
        forms = ("tril(a)", "tril(a,-1)", "tril(a,2)",
                 "triu(a)", "triu(a,1)", "triu(a,-2)")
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
        # 4000 seeded cases in one compiled
        # program: shapes cycle through extents
        # 0..5 by 0..6 (empty shapes and 1-by-1
        # included), the form cycles sixteen
        # tril/triu spellings. Values are v*2^e
        # with v in -4..4; Inf/-Inf/NaN/-(NaN)/-0/0
        # injected. The result shape and every
        # result element are folded into two
        # modular hashes by an exact code: sign,
        # exponent and the 53-bit significand
        # extracted by exact power-of-two scaling,
        # so a one-position or one-bit difference
        # anywhere in the 4000 results changes the
        # hash. Equal hashes and equal disp output
        # against the interpreter. (The NaN code
        # is sign-blind; a kept NaN's sign is
        # pinned bitwise above.)
        src = (
            "s=987654321; h1=0; h2=0;"
            " for c=1:4000"
            " nr=mod(c,6); nc=mod(c*7,7);"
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
            " if d==0, b=tril(a);"
            " elseif d==1, b=tril(a,-2);"
            " elseif d==2, b=tril(a,-1);"
            " elseif d==3, b=tril(a,1);"
            " elseif d==4, b=tril(a,2);"
            " elseif d==5, b=tril(a,99);"
            " elseif d==6, b=triu(a);"
            " elseif d==7, b=triu(a,-2);"
            " elseif d==8, b=triu(a,-1);"
            " elseif d==9, b=triu(a,1);"
            " elseif d==10, b=triu(a,2);"
            " elseif d==11, b=triu(a,-99);"
            " elseif d==12, b=tril(a,0);"
            " elseif d==13, b=triu(a,0);"
            " elseif d==14, b=tril(a,3);"
            " else b=triu(a,-3); end"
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
        # A user function named tril is the local
        # function, in both paths; an array named
        # tril is indexing.
        self.check("r=tril(3);\nfunction y=tril(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("tril=[7 8]; r=tril(2);", 8.0)
        self.check("triu=[7 8]; r=triu(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 4;5 6]; b=tril(a); y=b(2);"
                   "\nend\n", 5.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal k.
        self.check("a=[1 2;3 4]; d=1; b=tril(a,d);"
                   " r=b(3);", 2.0, path="interpreter")
        self.check("a=[1 2;3 4]; d=1; b=triu(a,d);"
                   " r=b(3);", 2.0, path="interpreter")
        # Fractional k: the interpreter truncates
        # it toward zero.
        self.check("a=[1 2;3 4]; b=tril(a,1.9); r=b(3);",
                   2.0, path="interpreter")
        self.check("a=[1 2;3 4]; b=tril(a,-1.9); r=b(2);",
                   3.0, path="interpreter")
        # An extra argument the interpreter
        # ignores. (An over-large k is its
        # OverflowError, below.)
        self.check("a=[1 2;3 4]; b=tril(a,0,5); r=b(1);",
                   1.0, path="interpreter")
        # A matrix-literal or nested argument is
        # not an array variable.
        self.check("b=tril([1 2;3 4]); r=b(2);", 3.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=tril(a'); r=b(2);",
                   2.0, path="interpreter")
        # Scalar context with an array result:
        # runtime fallback, the interpreter's
        # array stands.
        self.check("a=[1 2]; r=tril(a)+1;", 2.0,
                   path="interpreter")
        self.check("a=[1 2]; r=triu(a)+1;", 2.0,
                   path="interpreter")
        # Complex data never enters the real
        # subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=tril(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, run_source(
            "a=[3+4i 0]; b=tril(a); r=b(1);"
        ).env["r"].ravel()[0])

    def test_errors_stand(self):
        # No argument and a NaN/Inf k are
        # interpreter errors; the compiled path
        # must fall back and reproduce them, never
        # answer silently.
        for src in ("b=tril(); r=1;",
                    "b=triu(); r=1;",
                    "a=[1 2;3 4]; b=tril(a,0/0); r=b(1);",
                    "a=[1 2;3 4]; b=triu(a,1/0);"
                    " r=b(1);",
                    "a=[1 2;3 4]; b=tril(a,"
                    "100000000000000000000); r=b(3);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source;
        # exact agreement first, then the medians.
        # Before this step the source fell back,
        # so the interpreter time is the
        # pre-change time.
        src = ("a=zeros(30,40);"
               " for i=1:1200, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:10000, a(1)=k/10000;"
               " b=tril(a); s=s+b(1)+b(32); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tri263-") as td:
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
        print(f"tril hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
