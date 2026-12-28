#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for diag in the AOT subset (Plan-2 step 267).

diag was the next uncompiled simple family after
tril/triu (step 263): `a=[1 2;3 4]; b=diag(a); r=b(1);`
and `v=[1 2 3]; b=diag(v); r=b(2,2);` both fell back
to the interpreter (probed before implementation).
Now b = diag(a[, k]) with a signed integer literal k,
and the scalar-source forms, compile; the name in a
scalar context compiles only when the result is 1-by-1.

Semantics are the interpreter's diag, probed before
implementation and replicated exactly: a nonempty
vector or scalar constructs the (n+|k|)-square matrix
with the vector on the k-th diagonal and +0 elsewhere;
a matrix with both extents past 1 extracts the k-th
diagonal as a column, 0-by-1 past either extent;
every empty source extracts to 0-by-1. Kept elements
copy bit for bit, NaN payload, signed zero and Inf
included. A fractional k (the interpreter errors), a
non-literal or over-large k, an extra argument, a
matrix-literal or nested argument, and complex input
stay with the interpreter.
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
class TestAotDiag267(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None and math.isnan(expected):
                self.assertEqual(bits(value), bits(expected),
                                 src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_extract_forms(self):
        self.check("a=[1 2 3;4 5 6]; b=diag(a);"
                   " r=b(1)*10+b(2)+size(b,1)*100+size(b,2);",
                   216.0)
        self.check("a=[1 2 3;4 5 6]; b=diag(a,1);"
                   " r=b(1)*10+b(2);", 26.0)
        self.check("a=[1 2 3;4 5 6]; b=diag(a,-1); r=b(1);",
                   4.0)
        self.check("a=[1 2 3;4 5 6]; b=diag(a,+2); r=b(1);",
                   3.0)
        # k past either extent: 0-by-1.
        self.check("a=[1 2;3 4]; b=diag(a,99);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 1.0)
        self.check("a=[1 2;3 4]; b=diag(a,-99);"
                   " r=numel(b)+size(b,1)*10+size(b,2);", 1.0)
        # Source unmodified; in place both ways.
        self.check("a=[1 2;3 4]; b=diag(a); r=b(2)*10+a(2);",
                   43.0)
        self.check("a=[1 2;3 4]; a=diag(a); r=a(1)*10+a(2);",
                   14.0)
        self.check("v=[1 2 3]; v=diag(v); r=v(2,2)*10+v(1,2);",
                   20.0)

    def test_construct_forms(self):
        self.check("v=[1 2 3]; b=diag(v);"
                   " r=b(1,1)*100+b(2,2)*10+b(3,3)+b(1,2);",
                   123.0)
        self.check("v=[1;2;3]; b=diag(v);"
                   " r=b(1,1)*100+b(2,2)*10+b(3,3)+b(2,1);",
                   123.0)
        self.check("v=[1 2 3]; b=diag(v,1);"
                   " r=size(b,1)*1000+b(1,2)*100+b(2,3)*10"
                   "+b(3,4)+b(2,1);", 4123.0)
        self.check("v=[1 2 3]; b=diag(v,-2);"
                   " r=size(b,1)*1000+b(3,1)*100+b(4,2)*10"
                   "+b(5,3);", 5123.0)
        self.check("v=[1 2]; b=diag(v,99);"
                   " r=size(b,1)*10+b(1,100);", 1011.0)

    def test_scalar_forms(self):
        # Scalar source constructs (1+|k|)-square.
        self.check("x=7; b=diag(x); r=b(1);", 7.0)
        self.check("x=7; b=diag(x,1); r=b(1,2)*10+b(2,1);",
                   70.0)
        self.check("x=7; b=diag(x,-1); r=b(2,1)*10+b(1,2);",
                   70.0)
        self.check("x=-0; b=diag(x); r=1/b(1);", -math.inf)
        self.check("x=5; r=diag(x)+1;", 6.0)
        # Scalar context on an array: only a 1-by-1
        # result compiles.
        self.check("a=[7]; r=diag(a)+0;", 7.0)
        self.check("a=[1 2;3 4]; r=diag(a,1)+0;", 2.0)
        self.check("a=[1 2;3 4]; r=diag(a,-1)+0;", 3.0)
        self.check("a=[-0 1;2 3]; r=1/diag(a,-1);", 0.5)

    def test_nan_inf_signed_zero(self):
        self.check("a=[-0 1/0;-1/0 5e-324]; b=diag(a);"
                   " r=1/b(1);", -math.inf)
        self.check("v=[-0 1/0]; b=diag(v); r=1/b(1,1);",
                   -math.inf)
        self.check("v=[1 2]; b=diag(v,1); r=1/b(1,1);",
                   math.inf)
        self.check("a=[0/0 2;3 4]; b=diag(a); r=b(2);", 4.0)

    def test_empty_shapes(self):
        forms = ("diag(a)", "diag(a,-1)", "diag(a,2)")
        for shape in ("zeros(0,3)", "zeros(3,0)",
                      "zeros(0,0)", "zeros(1,0)",
                      "zeros(0,1)"):
            for form in forms:
                src = (f"a={shape}; b={form};"
                       " r=numel(b)+size(b,1)*10"
                       "+size(b,2);")
                self.check(src, 1.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program,
        # the step-263 exact-hash method: shapes cycle
        # extents 0..5 by 0..6 (empty, vector, matrix
        # and 1-by-1 included), k cycles eight literal
        # spellings. Inf/-Inf/NaN/-(NaN)/-0/0 injected.
        # Result shape and every element folded into
        # two modular hashes by an exact code; equal
        # hashes and disp output against the
        # interpreter. (NaN code sign-blind, as 263.)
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
            " d=mod(c,8);"
            " if d==0, b=diag(a);"
            " elseif d==1, b=diag(a,-2);"
            " elseif d==2, b=diag(a,-1);"
            " elseif d==3, b=diag(a,1);"
            " elseif d==4, b=diag(a,2);"
            " elseif d==5, b=diag(a,99);"
            " elseif d==6, b=diag(a,-99);"
            " else b=diag(a,0); end"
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
        self.check("r=diag(3);\nfunction y=diag(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("diag=[7 8]; r=diag(2);", 8.0)
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " a=[x 4;5 6]; b=diag(a); y=b(2);"
                   "\nend\n", 6.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal k.
        self.check("a=[1 2;3 4]; d=1; b=diag(a,d);"
                   " r=b(1);", 2.0, path="interpreter")
        # Fractional k: the interpreter errors, so
        # this is in test_errors_stand; an extra
        # argument is its error too. Matrix-literal
        # or nested argument is not a variable.
        self.check("b=diag([1 2;3 4]); r=b(2);", 4.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=diag(a'); r=b(2);",
                   4.0, path="interpreter")
        # Scalar context with an array result:
        # runtime fallback.
        self.check("a=[1 2;3 4]; r=diag(a)+1;", 2.0,
                   path="interpreter")
        self.check("x=5; r=diag(x,1)+1;", 1.0,
                   path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=diag(a); r=b(1);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, run_source(
            "a=[3+4i 0]; b=diag(a); r=b(1);"
        ).env["r"].ravel()[0])

    def test_errors_stand(self):
        for src in ("b=diag(); r=1;",
                    "a=[1 2;3 4]; b=diag(a,0.5); r=b(1);",
                    "a=[1 2;3 4]; b=diag(a,0/0); r=b(1);",
                    "a=[1 2;3 4]; b=diag(a,1/0); r=b(1);",
                    "v=[1 2]; b=diag(v,1,2); r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before this step the
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("a=zeros(40,40);"
               " for i=1:1600, a(i)=mod(i*7919,1000)/1000;"
               " end"
               " s=0; for k=1:10000, a(1)=k/10000;"
               " b=diag(a); s=s+b(1)+b(40); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-diag267-") as td:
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
        print(f"diag hot loop: interpreter {interp_ms:.1f} ms,"
              f" binary {binary_ms:.2f} ms,"
              f" {interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
