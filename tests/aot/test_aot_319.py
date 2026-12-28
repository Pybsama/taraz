#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for accumarray in the AOT subset
(step 319).

cat / horzcat / vertcat already compiled since
step 315, so accumarray -- the first candidate
of this step, none of accumarray, sortrows,
sub2ind/ind2sub, squeeze, permute, ipermute or
shiftdim being in aot.py before it -- is the
builtin brought in here. Now
b = accumarray(subs, val) /
accumarray(subs, val, sz) and the
scalar-operand forms compile, and the name in
a scalar context compiles only when the result
is 1-by-1.

Semantics are the interpreter's, probed before
implementation: a column or scalar subs lists
1-D subscripts giving a column result, an
r-by-2 subs holds one (row, col) pair per
value, a 1-by-2 row subs is ONE 2-D subscript,
val is a vector of the same count in storage
order or a scalar reused for every row, and sz
absent or empty sizes to the largest
subscript, a scalar / [m] sz is m-by-1, [m n]
sizes 2-D subs, and [1 n] / [m 1] reads 1-D
subscripts as linear indices into the row /
column. Empty subs keep their column count
(0-by-1 and 3-by-0 give 0-by-1, 0-by-2 gives
0-by-0 by default or the sz shape), empty bins
are +0, and each bin is the interpreter's
exact math.fsum of its group in input order:
a lone -0 bin is +0, cancellation is exact
(1e16, 1, -1e16 gives 1), a NaN bin keeps the
last NaN's sign, Inf with -Inf is the
canonical +NaN, and an fsum intermediate
overflow is Inf with the largest-magnitude
element's sign. In place computes aside. A
third dimension (1-by-3 row subs, r-by-3 subs,
0-by-3 empty subs), the fun / fillval /
issparse arguments, a cell subs, a
matrix-literal, nested, string or expression
subs / val, and complex or logical input stay
with the interpreter; a non-integer, zero,
negative or over-cap subscript, a val count
mismatch or matrix val, an sz that is a
column, of the wrong length, negative or
fractional, and subscripts past sz fall back
at run time so the interpreter's error stands.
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
NEG_NAN = struct.unpack(
    ">d", bytes.fromhex("fff8000000000000"))[0]


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotAccumarray319(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it, in which case both paths
        # must carry exactly those bits (the NaN
        # cases below feed accumarray NaNs of known
        # sign, so its own fsum sign is pinned).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None \
                    and math.isnan(expected):
                self.assertEqual(bits(value),
                                 bits(expected), src)
                self.assertEqual(bits(interp),
                                 bits(expected), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value),
                             bits(expected), src)

    def test_assignment_forms(self):
        # 1-D column subs: bins to the largest
        # subscript, empty bins +0.
        self.check("s=[1;2;4;2;4];"
                   " v=[10;20;30;40;50];"
                   " b=accumarray(s,v);"
                   " r=b(2)*100+b(3)*10+b(4)"
                   "+size(b,1)*1000+size(b,2);",
                   10081.0)
        # 2-D subs, one pair per value.
        self.check("s=[1 2;2 1;1 2]; v=[10;20;30];"
                   " b=accumarray(s,v);"
                   " r=b(1,2)*10+b(2,1)"
                   "+size(b,1)*100+size(b,2)*1000;",
                   2620.0)
        # A 1-by-2 row subs is ONE 2-D subscript.
        self.check("s=[2 1]; v=9; b=accumarray(s,v);"
                   " r=b(2,1)*10+size(b,1)*100+size(b,2);",
                   291.0)
        # Scalar val reused; scalar subs and val.
        self.check("s=[1;2;2]; b=accumarray(s,5);"
                   " r=b(1)*10+b(2);", 60.0)
        self.check("x=2; b=accumarray(x,7);"
                   " r=b(2)*10+size(b,1);", 72.0)
        self.check("s=[2]; v=[7]; b=accumarray(s,v);"
                   " r=b(1)*10+b(2);", 7.0)
        # val as a row vector reads in storage
        # order, as a column does.
        self.check("s=[1;2]; v=[10 20];"
                   " b=accumarray(s,v); r=b(2);", 20.0)
        # sz forms: [m], a scalar sz, [m n], an sz
        # variable, [] for the default, and the
        # linear-indexed row / column.
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v,[3]);"
                   " r=b(3)*10+size(b,1)*100+size(b,2);",
                   301.0)
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v,3); r=size(b,1);",
                   3.0)
        self.check("s=[1 2;1 2]; v=[10;20];"
                   " b=accumarray(s,v,[2 3]);"
                   " r=b(1,2)*10+size(b,1)*100"
                   "+size(b,2)*1000;", 3500.0)
        self.check("s=[1;2]; v=[10;20]; z=[3 1];"
                   " b=accumarray(s,v,z);"
                   " r=b(2)*10+size(b,1);", 203.0)
        self.check("s=[1;2]; v=[10;20]; z=3;"
                   " b=accumarray(s,v,z); r=size(b,1);",
                   3.0)
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v,[]); r=b(2);",
                   20.0)
        self.check("s=[3;1]; v=[30;10];"
                   " b=accumarray(s,v,[1 3]);"
                   " r=b(3)*10+size(b,1)*100+size(b,2);",
                   403.0)
        self.check("s=[3;1]; v=[30;10];"
                   " b=accumarray(s,v,[3 1]);"
                   " r=b(3)*10+size(b,1)*100+size(b,2);",
                   601.0)

    def test_empty_subs(self):
        # Empty subs keep their column count:
        # 0-by-1 and 3-by-0 are 1-D (0-by-1), 0-by-2
        # is 2-D (0-by-0 by default, the sz shape
        # when given); a scalar val with no rows
        # is likewise empty.
        self.check("s=zeros(0,1); v=zeros(0,1);"
                   " b=accumarray(s,v);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("s=zeros(3,0); v=zeros(0,1);"
                   " b=accumarray(s,v);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("s=zeros(0,0); v=zeros(0,1);"
                   " b=accumarray(s,v);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("s=zeros(0,2); v=zeros(0,1);"
                   " b=accumarray(s,v);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("s=zeros(0,2); v=zeros(0,1);"
                   " b=accumarray(s,v,[0 3]);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("s=zeros(0,2); v=5;"
                   " b=accumarray(s,v,[2 3]);"
                   " r=size(b,1)*10+size(b,2);", 23.0)
        self.check("s=zeros(0,1); v=5;"
                   " b=accumarray(s,v,[0]);"
                   " r=size(b,1)*10+size(b,2);", 1.0)

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles.
        self.check("s=[1;1]; v=[3;4];"
                   " r=accumarray(s,v)+1;", 8.0)
        self.check("s=[1 1]; v=5;"
                   " r=accumarray(s,v)+1;", 6.0)
        self.check("s=[1;1]; v=[3;4];"
                   " r=accumarray(s,v,[1 1])+1;", 8.0)
        # A wider result stays with the interpreter
        # (the array itself, read at its first
        # element by the result plumbing).
        self.check("s=[1;2]; v=[3;4];"
                   " r=accumarray(s,v);", 3.0,
                   path="interpreter")

    def test_exact_fsum_bins(self):
        # Exact cancellation a plain double sum
        # would lose, in input order per bin.
        self.check("s=[1;1;1]; v=[1e16;1;-1e16];"
                   " b=accumarray(s,v); r=b(1);", 1.0)
        self.check("s=[1;2;1;2;1];"
                   " v=[1e16;5;1;5;-1e16];"
                   " b=accumarray(s,v);"
                   " r=b(1)*10+b(2);", 20.0)
        # A lone -0 bin and an empty bin are +0.
        self.check("s=[1;3]; v=[-0;-0];"
                   " b=accumarray(s,v); r=1/b(1);",
                   math.inf)
        self.check("s=[2]; v=[7]; b=accumarray(s,v);"
                   " r=1/b(1);", math.inf)
        # Subnormal bins add exactly.
        self.check("s=[1;1]; v=[5e-324;5e-324];"
                   " b=accumarray(s,v); r=b(1)/5e-324;",
                   2.0)
        # An fsum intermediate overflow is Inf with
        # the largest-magnitude element's sign,
        # even when a later element would cancel.
        self.check("s=[1;1]; v=[1e308;1e308];"
                   " b=accumarray(s,v); r=b(1);",
                   math.inf)
        self.check("s=[1;1;1];"
                   " v=[-1e308;-1e308;1e308];"
                   " b=accumarray(s,v); r=b(1);",
                   -math.inf)
        # Inf alone is itself; Inf with -Inf is
        # the canonical +NaN, a NaN beside them
        # included.
        self.check("s=[1;1]; v=[1/0;1];"
                   " b=accumarray(s,v); r=b(1);",
                   math.inf)
        self.check("s=[1;1]; v=[1/0;-1/0];"
                   " b=accumarray(s,v); r=b(1);",
                   math.nan)
        self.check("s=[1;1;1];"
                   " v=[0*(1/0);1/0;-1/0];"
                   " b=accumarray(s,v); r=b(1);",
                   math.nan)
        # A NaN bin keeps the last NaN's sign: the
        # interpreter's 0*(1/0) is the negative
        # NaN, negating it the positive one.
        self.check("s=[1]; v=[0*(1/0)];"
                   " b=accumarray(s,v); r=b(1);",
                   NEG_NAN)
        self.check("s=[1;1];"
                   " v=[0*(1/0);-(0*(1/0))];"
                   " b=accumarray(s,v); r=b(1);",
                   math.nan)
        self.check("s=[1;1];"
                   " v=[-(0*(1/0));0*(1/0)];"
                   " b=accumarray(s,v); r=b(1);",
                   NEG_NAN)
        self.check("s=[1;1]; v=[1/0;0*(1/0)];"
                   " b=accumarray(s,v); r=b(1);",
                   NEG_NAN)

    def test_in_place(self):
        # The target also an operand -- subs, val
        # or sz -- computes aside.
        self.check("s=[1;2;2]; v=[10;20;30];"
                   " s=accumarray(s,v);"
                   " r=s(1)*10+s(2);", 150.0)
        self.check("s=[1;2;2]; v=[10;20;30];"
                   " v=accumarray(s,v);"
                   " r=v(1)*10+v(2);", 150.0)
        self.check("s=[1;2]; v=[10;20]; z=[3 1];"
                   " z=accumarray(s,v,z);"
                   " r=size(z,1)*10+z(2);", 50.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (1-D subs, 2-D subs, sz [5], linear sz
        # [1 5], scalar val, in place, 2-D subs
        # with an sz variable [3 4], and a 1-by-2
        # row subs with scalar val), row counts
        # cycle 0..8, subscripts land in 1..4 /
        # 1..3-by-1..4, and the values are v*2^e
        # with v in -3..3 and e in -2..2, with
        # Inf/-Inf, both NaN signs, -0, +/-1e308
        # and 5e-324 injected. The shape and every
        # element are folded into two modular
        # hashes by an exact code: sign (a NaN's
        # included, by 1/x), exponent and the
        # 53-bit significand extracted by exact
        # power-of-two scaling, so a one-position
        # or one-bit difference anywhere changes
        # the hash. Equal hashes, equal element
        # count and equal disp output against the
        # interpreter.
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
                " if x~=x, code=4000001;"
                " sg=(1/x<0); ex=0;"
                " elseif x==1/0, code=4000002; sg=0; ex=0;"
                " elseif x==-1/0, code=4000003; sg=0; ex=0;"
                " elseif x==0, code=4000004;"
                " sg=(1/x<0); ex=0;"
                " else sg=(x<0);"
                " ex=floor(log(abs(x))/log(2));"
                " mant=abs(x)/2^ex;"
                " while mant>=2, mant=mant/2; ex=ex+1; end"
                " while mant<1, mant=mant*2; ex=ex-1; end"
                " code=round(mant*4503599627370496); end"
                " h1=mod(h1*1000003+mod(code,2147483647)"
                "+sg*7+ex+2000,2147483647);"
                " h2=mod(h2*999983+mod(code,1000000007)"
                "+sg*13+ex+2000,1000000007);"
                " end")
        value = (
            " s=mod(s*48271,2147483647);"
            " v=mod(s,7)-3; t=mod(s,89);"
            " e=mod(s,5)-2;"
            " %s=v*2^e;"
            " if t==0, %s=1/0; elseif t==1, %s=-1/0;"
            " elseif t==2, %s=0*(1/0);"
            " elseif t==3, %s=-(0*(1/0));"
            " elseif t==4, %s=-0;"
            " elseif t==5, %s=1e308;"
            " elseif t==6, %s=-1e308;"
            " elseif t==7, %s=5e-324; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0; val=0;"
            " v=0; t=0; e=0; n=0; d=0;"
            " sub=zeros(1,1); vv=zeros(1,1);"
            " b=zeros(1,1); z=zeros(1,2);"
            " for cc=1:4000"
            " d=mod(cc,8); n=mod(cc,9);"
            " if d==1 || d==6, n=2+mod(cc,7); end"
            " if d==7, n=1; end"
            " if d==1 || d==6, sub=zeros(n,2);"
            " elseif d==7, sub=zeros(1,2);"
            " else sub=zeros(n,1); end"
            " for i=1:numel(sub)"
            " s=mod(s*48271,2147483647);"
            " if d==1 || d==6 || d==7,"
            " sub(i)=mod(s,3)+1;"
            " if i>n, sub(i)=mod(s,4)+1; end"
            " else sub(i)=mod(s,4)+1; end"
            " end"
            " vv=zeros(n,1);"
            " for i=1:numel(vv)"
            + (value % (("val",) * 9))
            + " vv(i)=val; end"
            + (value % (("x",) * 9))
            + " z(1)=3; z(2)=4;"
              " if d==0, b=accumarray(sub,vv);"
              " elseif d==1, b=accumarray(sub,vv);"
              " elseif d==2, b=accumarray(sub,vv,[5]);"
              " elseif d==3, b=accumarray(sub,vv,[1 5]);"
              " elseif d==4, b=accumarray(sub,x);"
              " elseif d==5, sub=accumarray(sub,vv);"
              " b=sub;"
              " elseif d==6, b=accumarray(sub,vv,z);"
              " else b=accumarray(sub,x); end"
              " el=el+numel(b);"
            + fold("b")
            + " end"
              " disp(h1); disp(h2); disp(el); r=h1;")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value_out, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = run_source(src)
        self.assertEqual(bits(value_out),
                         bits(interp.env["r"].ravel()[0]))
        self.assertEqual(out.getvalue().splitlines(),
                         interp.output)
        elements = int(float(interp.output[2]))
        print(f"accumarray seeded batch: 4000 cases, "
              f"{elements} elements folded, "
              f"hashes equal")
        self.assertGreater(elements, 15000)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named accumarray is the
        # local function, in both paths; an array
        # named accumarray is indexing.
        self.check("r=accumarray(3);\n"
                   "function y=accumarray(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("accumarray=[7 8];"
                   " r=accumarray(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " s=[1;1]; v=[x;x+1];"
                   " b=accumarray(s,v); y=b(1);\nend\n",
                   5.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("s=[1;2]; v=[10;20];"
                   " r=sum(accumarray(s,v));", 30.0,
                   path="interpreter")
        self.check("s=[1;2]; v=[10;20];"
                   " disp(accumarray(s,v)); r=1;",
                   1.0, path="interpreter")
        self.check("s=[1;2]; v=[10;20];"
                   " accumarray(s,v); r=1;", 1.0,
                   path="interpreter")
        # A third dimension, the fun / fillval
        # arguments, a matrix-literal or expression
        # operand stay with the interpreter.
        self.check("s=[1 1 1]; v=5;"
                   " b=accumarray(s,v); r=b(1);", 5.0,
                   path="interpreter")
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v,[],@sum);"
                   " r=b(2);", 20.0, path="interpreter")
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v,[],[],99);"
                   " r=b(2);", 20.0, path="interpreter")
        self.check("b=accumarray([1;2],[10;20]);"
                   " r=b(2);", 20.0, path="interpreter")
        self.check("s=[1;2]; v=[10;20];"
                   " b=accumarray(s,v+1); r=b(2);",
                   21.0, path="interpreter")
        # Complex and logical input never enter
        # the real subset.
        self.check("s=[1;2]; v=[1+2i;3];"
                   " b=accumarray(s,v); r=real(b(1));",
                   1.0, path="interpreter")
        self.check("s=[1;2]; v=[true;false];"
                   " b=accumarray(s,v); r=b(1);", 1.0,
                   path="interpreter")

    def test_errors_stand(self):
        for src in ("s=[0;2]; v=[1;2];"
                    " b=accumarray(s,v); r=1;",
                    "s=[1.5;2]; v=[1;2];"
                    " b=accumarray(s,v); r=1;",
                    "s=[1;2]; v=[1;2;3];"
                    " b=accumarray(s,v); r=1;",
                    "s=[1;2]; v=[1 2;3 4];"
                    " b=accumarray(s,v); r=1;",
                    "s=[1;3]; v=[1;2];"
                    " b=accumarray(s,v,[2]); r=1;",
                    "s=[1;2]; v=[1;2];"
                    " b=accumarray(s,v,[2 2]); r=1;",
                    "s=[1 2;3 4]; v=[1;2];"
                    " b=accumarray(s,v,[2 2]); r=1;",
                    "s=[1;2]; v=[1;2]; z=[2;1];"
                    " b=accumarray(s,v,z); r=1;",
                    "s=[1;2]; v=[1;2]; z=[-1 1];"
                    " b=accumarray(s,v,z); r=1;",
                    "b=accumarray(); r=1;",
                    "s=[1;2]; b=accumarray(s); r=1;",
                    "b=accumarray(y,2); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 319 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("s=zeros(10000,1); v=zeros(10000,1);"
               " for i=1:numel(s),"
               " s(i)=mod(i,100)+1; v(i)=i; end"
               " t=0; for k=1:100,"
               " b=accumarray(s,v);"
               " t=t+b(1)+b(100);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-accumarray319-") as td:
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
        print(f"accumarray hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
