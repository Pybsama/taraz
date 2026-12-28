#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for dot in the AOT subset (step 371).

dot was not in aot.py before this step (nnz
compiled since step 367, kron since 283; cross,
find, squeeze and permute are still out). Now
dot(a, b) / dot(a, b, dim) in a scalar context
compile, operands array variables or scalar
variables / numeric literals.

Semantics are the interpreter's _dot_builtin,
probed before implementation: two vectors of
equal length (row, column or mixed, empty
1-by-0 / 0-by-1 / 0-by-0 included) give the
scalar sum of the element products, a scalar
operand being a length-1 vector; with a
literal dim the shapes must match and the
result must be 1-by-1 (dim 1 needs one column,
dim 2 one row, dim >= 3 the elementwise
product of a 1-by-1 pair, its -0 kept where
the summed form's +0 seed loses it). The
products accumulate in long double in NumPy's
pairwise order, as the interpreter's np.sum
over the long-double products has it, so
dot([1e200 1e200], [1e200 -1e200]) is 0, not
Inf - Inf. A length or shape mismatch, a
matrix dot whose result is a row/column
vector, and a slice over 8192 elements (where
NumPy's long-double sum leaves the replicated
pairwise order, probed exact to 8192 and
diverging above) fall back at run time so the
interpreter's answer or error stands, as do a
non-literal, zero, negative or fractional
dim, a matrix-literal, nested, string or
expression operand, a wrong argument count,
and complex or logical input, and an array or
user function named dot keeps its meaning.
The sign of a NaN created by 0/0 itself
already differs between the paths
(pre-existing, as cumsum's step noted); given
the same input bits a product NaN keeps its
sign, Inf * 0 included.
"""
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
class TestAotDot371(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value),
                             bits(expected), src)

    def test_vector_forms(self):
        # Row, column and mixed orientations of
        # the same vectors; empty in each
        # spelling; a scalar operand either side.
        self.check("a=[1 2 3]; b=[4 5 6];"
                   " r=dot(a,b);", 32.0)
        self.check("a=[1;2;3]; b=[4;5;6];"
                   " r=dot(a,b);", 32.0)
        self.check("a=[1;2;3]; b=[4 5 6];"
                   " r=dot(a,b);", 32.0)
        self.check("a=[1 2 3]; b=[4;5;6];"
                   " r=dot(a,b);", 32.0)
        self.check("a=zeros(1,0); b=zeros(0,1);"
                   " r=dot(a,b);", 0.0)
        self.check("a=zeros(0,0); b=zeros(0,0);"
                   " r=dot(a,b);", 0.0)
        self.check("a=[3]; x=4; r=dot(a,x);", 12.0)
        self.check("x=3; b=[4]; r=dot(x,b);", 12.0)
        self.check("x=3; r=dot(x,4);", 12.0)
        self.check("r=dot(3,-4);", -12.0)
        # Long-double products: cancelling
        # extremes stay finite, a lone -0 product
        # sums to +0, subnormal products underflow
        # to +0, and Inf * 0 is the negative NaN
        # bit for bit.
        self.check("a=[1e200 1e200];"
                   " b=[1e200 -1e200];"
                   " r=dot(a,b);", 0.0)
        self.check("a=[-0]; b=[5]; r=dot(a,b);", 0.0)
        self.check("a=[5e-324]; b=[5e-324];"
                   " r=dot(a,b);", 0.0)
        value, path = run_aot(
            "a=[1/0 1]; b=[0 1]; r=dot(a,b);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         "fff8000000000000")
        self.check("a=[0/0 1]; b=[1 1];"
                   " r=dot(a,b);")
        # Repeated use, a condition, a comparison.
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(a,b)+dot(b,a)*10;", 121.0)
        self.check("a=[1 -1]; b=[1 1];"
                   " if dot(a,b)>0, r=7;"
                   " else r=8; end", 8.0)
        self.check("a=linspace(0,1,2000);"
                   " b=linspace(1,2,2000);"
                   " r=dot(a,b);")

    def test_dim_forms(self):
        # dim 1 with one column, dim 2 with one
        # row, dim >= 3 the 1-by-1 elementwise
        # product with its -0 kept.
        self.check("a=[1;2]; b=[3;4];"
                   " r=dot(a,b,1);", 11.0)
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(a,b,2);", 11.0)
        self.check("a=[2]; b=[3]; r=dot(a,b,3);",
                   6.0)
        self.check("a=-0; b=5; r=dot(a,b,99);", -0.0)
        self.check("a=zeros(0,1); b=zeros(0,1);"
                   " r=dot(a,b,1);", 0.0)
        self.check("a=zeros(1,0); b=zeros(1,0);"
                   " r=dot(a,b,2);", 0.0)
        # Inside a user function body.
        self.check("function y=f(x), y=dot(x,x); end"
                   " r=f(3)+f(-2)*10;", 49.0)
        # An array or a user function named dot
        # keeps the interpreter's meaning.
        self.check("dot=[10 20 30]; r=dot(2);", 20.0)
        self.check("function y=dot(x), y=x+100; end"
                   " r=dot(5);", 105.0)

    def test_seeded_batch_bitwise(self):
        # 2000 seeded cases in one compiled
        # program: the form cycles six spellings
        # (plain row-by-column, dim 2 row-by-row,
        # dim 1 column-by-column, both plain
        # orders, in a condition, squared), the
        # length cycles 0..259 crossing the
        # pairwise 8/128 boundaries, and the
        # values are v*2^e with v in -3..3 and e
        # in -2..2, with -0, NaN, +/-Inf,
        # +/-1e308 and 5e-324 injected. A NaN /
        # Inf / -0 result maps to a sentinel
        # before hashing (the 0/0 NaN sign is
        # pre-existing path difference, not
        # dot's), so any other one-bit difference
        # anywhere changes the hash.
        def value(target):
            return (
                " s=mod(s*48271,2147483647);"
                " v=mod(s,7)-3; t=mod(s,89);"
                " e=mod(s,5)-2;"
                f" {target}=v*2^e;"
                f" if t==4, {target}=-0;"
                f" elseif t==5, {target}=0/0;"
                f" elseif t==6, {target}=1/0;"
                f" elseif t==7, {target}=-1/0;"
                f" elseif t==8, {target}=1e308;"
                f" elseif t==9, {target}=-1e308;"
                f" elseif t==10, {target}=5e-324;"
                " end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " v=0; t=0; e=0; d=0; n=0; L=0;"
            " a=zeros(1,1); b=zeros(1,1);"
            " for cc=1:2000"
            " d=mod(cc,6); L=mod(cc*37,260);"
            " if d==1,"
            " a=zeros(1,L); b=zeros(1,L);"
            " elseif d==2,"
            " a=zeros(L,1); b=zeros(L,1);"
            " else"
            " a=zeros(1,L); b=zeros(L,1);"
            " end"
            " for i=1:L"
            + value("a(i)") + value("b(i)") +
            " end"
            " if d==0,"
            " n=dot(a,b);"
            " elseif d==1,"
            " n=dot(a,b,2);"
            " elseif d==2,"
            " n=dot(a,b,1);"
            " elseif d==3,"
            " n=dot(a,b)+dot(b,a)*3;"
            " elseif d==4,"
            " if dot(a,b)>0, n=dot(a,b)+10;"
            " else n=dot(a,b); end"
            " else"
            " n=dot(a,b)^2;"
            " end"
            " if n~=n, n=999;"
            " elseif n==1/0, n=888;"
            " elseif n==-1/0, n=777;"
            " elseif n==0 && 1/n==-1/0, n=666;"
            " end"
            " el=el+L;"
            " h1=mod(h1*1000003+mod(n,100000)*100"
            "+L*10+d,2147483647);"
            " h2=mod(h2*999983+mod(n,100000)*100"
            "+L*10+d,1000000007);"
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        env = run_source(src).env
        interp = float(env["r"].ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))
        print(f"dot seeded batch: 2000 cases, "
              f"{int(env['el'].ravel()[0])} vector "
              f"elements per operand")

    def test_fallbacks_stay_with_interpreter(self):
        # A matrix dot's vector result, an
        # over-long slice, and the dim forms
        # whose result is not 1-by-1.
        self.check("a=[1 2;3 4]; b=[5 6;7 8];"
                   " r=dot(a,b);",
                   26.0, path="interpreter")
        self.check("a=linspace(0,1,9000);"
                   " b=linspace(1,2,9000);"
                   " r=dot(a,b);",
                   path="interpreter")
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(a,b,1);",
                   3.0, path="interpreter")
        self.check("a=[1;2]; b=[3;4];"
                   " r=dot(a,b,2);",
                   3.0, path="interpreter")
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(a,b,3);",
                   3.0, path="interpreter")
        # A matrix-literal, expression, nested,
        # logical, complex and string operand,
        # and a non-literal / fractional / zero
        # dim.
        self.check("b=[4 5 6]; r=dot([1 2 3],b);",
                   32.0, path="interpreter")
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(a+1,b);",
                   18.0, path="interpreter")
        self.check("a=[1 2]; b=[3 4];"
                   " r=dot(dot(a,b),2);",
                   22.0, path="interpreter")
        self.check("a=[1 2]; b=a>1;"
                   " r=dot(b,b);",
                   1.0, path="interpreter")
        value, path = run_aot(
            "a=[1+2i]; b=[3]; r=dot(a,b);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value), 3 - 6j)
        self.check("a=[1 2]; b=[3 4]; d=2;"
                   " r=dot(a,b,d);",
                   11.0, path="interpreter")
        # Onto an array target: the full-shape
        # assignment is the interpreter's, as
        # nnz's is.
        self.check("a=[1;2]; b=[3;4]; c=[9 9];"
                   " c=dot(a,b,1);"
                   " r=c(1)+size(c,1)*10"
                   "+size(c,2)*100;",
                   121.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2]; b=[3 4];"
                    " [r,s]=dot(a,b);",
                    "a=[1 2]; r=dot(a);",
                    "r=dot();",
                    "a=[1 2]; b=[3]; r=dot(a,b);",
                    "a=[1 2]; b=[3 4 5];"
                    " r=dot(a,b,2);",
                    "a=[1 2]; b=[3 4];"
                    " r=dot(a,b,0);",
                    "a=[1 2]; b=[3 4];"
                    " r=dot(a,b,1.5);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 371 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=linspace(0,1,2000);"
               " b=linspace(1,2,2000);"
               " t=0; for k=1:2000,"
               " t=t+dot(a,b);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-dot371-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertEqual(
                bits(float(out.stdout.strip())),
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
        print(f"dot hot loop: "
              f"interpreter {interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
