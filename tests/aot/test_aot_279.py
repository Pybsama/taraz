#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for repmat in the AOT subset (step 279).

repmat was uncompiled: `a=[1 2;3 4];
b=repmat(a,2,3); r=b(4,6);` fell back to the
interpreter. Now b = repmat(a, m, n) /
repmat(a, [m n]) / repmat(a, k) and the
scalar-source forms compile, with m and n
nonnegative integer literals.

Semantics are the interpreter's _dims plus
np.tile, probed before implementation and
replicated exactly: the source tiles m-by-n,
copied bit for bit (NaN payload, signed zero,
Inf), empty shapes included; a lone k is
k-by-k (a lone [k] too) and a lone [] is the
identity copy; a size matrix reads in
column-major order; trailing literal 1
repetitions past the second are trimmed; in
place computes aside. A tiled extent past the
compiled dimension cap falls back at run time
so the interpreter's own answer or error
stands; the name in a scalar context compiles
only for a 1-by-1 result. A fractional,
negative, non-literal or over-large
repetition, a third repetition past 1 (a 3-D
result), a size vector mixed with other
repetitions, a matrix-literal or nested
source, and complex input stay with the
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
class TestAotRepmat279(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it (the sign of a NaN created
        # by 0/0 itself already differs between the
        # paths, pre-existing and not this step's).
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)

    def test_array_forms(self):
        # Tiling under every form.
        self.check("a=[1 2;3 4]; b=repmat(a,2,3);"
                   " r=b(4,6)*10+size(b,1)*10+size(b,2);",
                   86.0)
        self.check("a=[1 2;3 4]; b=repmat(a,3,1);"
                   " r=b(5,2)*10+size(b,1);", 26.0)
        self.check("a=[1 2;3 4]; b=repmat(a,1,4);"
                   " r=b(2,7)*10+size(b,2);", 38.0)
        self.check("a=[1 2;3 4]; b=repmat(a,2);"
                   " r=b(3,3)*10+size(b,1)*10+size(b,2);",
                   54.0)
        self.check("a=[1 2;3 4]; b=repmat(a,[2 3]);"
                   " r=b(4,5)*10+size(b,2);", 36.0)
        self.check("a=[1 2;3 4]; b=repmat(a,[2;3]);"
                   " r=size(b,1)*10+size(b,2);", 46.0)
        self.check("a=[1 2;3 4]; b=repmat(a,[2]);"
                   " r=size(b,1)*10+size(b,2);", 44.0)
        self.check("a=[1 2;3 4]; b=repmat(a,[]);"
                   " r=b(2,2)*10+size(b,1)*10+size(b,2);",
                   62.0)
        # Trailing literal 1 repetitions trim away.
        self.check("a=[1 2;3 4]; b=repmat(a,2,2,1);"
                   " r=b(3,3)+size(b,3);", 2.0)
        self.check("a=[1 2;3 4]; b=repmat(a,2,2,1,1);"
                   " r=b(4,4);", 4.0)
        self.check("a=[1 2;3 4]; b=repmat(a,[2 2 1]);"
                   " r=b(4,4);", 4.0)
        # A size matrix reads column-major, as
        # _dims ravels it: [2 1;1 1] is reps
        # (2,1,1,1), a 2-by-1 tile.
        self.check("a=[1 2;3 4]; b=repmat(a,[2 1;1 1]);"
                   " r=size(b,1)*10+size(b,2)+b(3,2);",
                   44.0)
        # The source is unmodified; the result feeds
        # other compiled forms.
        self.check("a=[1 2;3 4]; b=repmat(a,2,2);"
                   " r=sum(sum(b))+a(2,2);", 44.0)
        self.check("a=[1 2;3 4]; b=repmat(a,2,2);"
                   " c=flip(b); r=c(1,1);", 3.0)
        # Bit-for-bit copies: -0, Inf, denormal.
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=repmat(a,2,2); r=1/b(3,3);",
                   -math.inf)
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=repmat(a,3,3); r=b(5,6);",
                   math.inf)
        self.check("a=[-0 1/0;5e-324 -1/0];"
                   " b=repmat(a,2,2); r=b(2,1)/5e-324;",
                   1.0)
        self.check("a=[0/0 2]; b=repmat(a,2,2); r=b(2,2);")

    def test_in_place_and_reassignment(self):
        self.check("a=[1 2;3 4]; a=repmat(a,2,1);"
                   " r=a(3,2)*10+size(a,1);", 24.0)
        self.check("a=[1 2 3];"
                   " for k=1:10, a=repmat(a,1,1); end"
                   " r=a(3);", 3.0)
        self.check("a=[1 2;3 4]; b=repmat(a,2,2);"
                   " b=repmat(a,3,1);"
                   " r=b(6,2)*10+size(b,1);", 46.0)
        # In place to an empty shape stands.
        self.check("a=[1 2;3 4]; a=repmat(a,0,2);"
                   " r=size(a,1)*10+size(a,2);", 4.0)

    def test_empty_shapes(self):
        self.check("a=[1 2;3 4]; b=repmat(a,0,3);"
                   " r=size(b,1)*10+size(b,2);", 6.0)
        self.check("a=[1 2;3 4]; b=repmat(a,2,0);"
                   " r=size(b,1)*10+size(b,2);", 40.0)
        self.check("a=[1 2;3 4]; b=repmat(a,0);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("a=zeros(0,3); b=repmat(a,2,2);"
                   " r=size(b,1)*10+size(b,2);", 6.0)
        self.check("a=zeros(3,0); b=repmat(a,2,2);"
                   " r=size(b,1)*10+size(b,2);", 60.0)
        self.check("a=zeros(0,0); b=repmat(a,2,3);"
                   " r=size(b,1)*10+size(b,2);", 0.0)
        self.check("a=zeros(0,3); b=repmat(a,[]);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        # A huge repetition beside a zero source
        # extent still compiles: that side stays 0.
        self.check("a=zeros(0,3);"
                   " b=repmat(a,3000000000,1);"
                   " r=size(b,1)*10+size(b,2);", 3.0)
        self.check("a=zeros(2,0);"
                   " b=repmat(a,1,3000000000);"
                   " r=size(b,1)*10+size(b,2);", 20.0)

    def test_scalar_source_and_context(self):
        self.check("x=5; b=repmat(x,2,3);"
                   " r=b(2,3)+size(b,1)*10+size(b,2);",
                   28.0)
        self.check("x=5; b=repmat(x,3);"
                   " r=b(3,3)+size(b,1)*10+size(b,2);",
                   38.0)
        self.check("x=5; b=repmat(x,[2 2]);"
                   " r=sum(sum(b));", 20.0)
        for tail in ("1,1", "1", "[]", "[1 1]",
                     "1,1,1"):
            self.check(f"x=5; b=repmat(x,{tail});"
                       " r=b(1)+size(b,1)*10+size(b,2);",
                       16.0)
        self.check("x=-0; b=repmat(x,2,3); r=1/b(2,3);",
                   -math.inf)
        self.check("x=1/0; b=repmat(x,2,2); r=b(2,2);",
                   math.inf)
        self.check("x=5; b=repmat(x,0,2);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        self.check("x=5; b=repmat(x,2,0);"
                   " r=size(b,1)*10+size(b,2);", 20.0)
        # Scalar context compiles only at 1-by-1.
        self.check("a=[7]; r=repmat(a,1,1)+1;", 8.0)
        self.check("a=[7]; r=repmat(a,[])+1;", 8.0)
        self.check("x=7; r=repmat(x,1)+1;", 8.0)
        self.check("x=7; r=repmat(x,[])+1;", 8.0)
        self.check("a=[1 2]; r=repmat(a,1,1)+1;",
                   2.0, path="interpreter")
        self.check("x=7; r=repmat(x,2,2)+1;",
                   8.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 4000 seeded array cases plus 1000 seeded
        # scalar-source cases in one compiled
        # program: every element of every result
        # and both extents are hashed bit for bit
        # (sign, exponent, mantissa code), so a
        # one-bit difference anywhere changes the
        # printed hashes against the interpreter.
        # Array tiles hold 72/36/48/48/48/12/12/108
        # elements per form (192000 over the 4000
        # cases); scalar tiles 6/9/1/4/4 (4800 over
        # the 1000): 196800 elements compared.
        hash_body = (
            " h1=mod(h1*1000003+size(b,1)*131"
            "+size(b,2),2147483647);"
            " for t=1:numel(b) x=b(t);"
            " if x~=x, code=4000001; sg=0; ex=0;"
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
        src = (
            "s=987654321; h1=0; h2=0; a=zeros(3,4);"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " for c=1:4000"
            " for i=1:12"
            " s=mod(s*48271,2147483647);"
            " a(i)=(mod(s,2000001)-1000000)/997;"
            " if mod(c+i,997)==0, a(i)=-0;"
            " elseif mod(c+i,991)==0, a(i)=1/0;"
            " elseif mod(c+i,983)==0, a(i)=0/0;"
            " elseif mod(c+i,977)==0, a(i)=5e-324;"
            " end end"
            " f=mod(c,8);"
            " if f==0, b=repmat(a,2,3);"
            " elseif f==1, b=repmat(a,3,1);"
            " elseif f==2, b=repmat(a,1,4);"
            " elseif f==3, b=repmat(a,2);"
            " elseif f==4, b=repmat(a,[2 2]);"
            " elseif f==5, b=repmat(a,[]);"
            " elseif f==6, b=repmat(a,1,1,1);"
            " else b=repmat(a,3,3); end"
            + hash_body +
            " end"
            " for c=1:1000"
            " s=mod(s*48271,2147483647);"
            " x=(mod(s,2000001)-1000000)/997;"
            " if mod(c,331)==0, x=-0;"
            " elseif mod(c,337)==0, x=-1/0; end"
            " f=mod(c,5);"
            " if f==0, b=repmat(x,2,3);"
            " elseif f==1, b=repmat(x,3);"
            " elseif f==2, b=repmat(x,[]);"
            " elseif f==3, b=repmat(x,[2 2]);"
            " else b=repmat(x,1,4); end"
            + hash_body +
            " end"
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
        self.check("r=repmat(3);\n"
                   "function y=repmat(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("repmat=[7 8]; r=repmat(2);", 8.0)
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " b=repmat(x,2,2); y=b(2,2)+1;\nend\n",
                   4.0)

    def test_fallbacks_stay_with_interpreter(self):
        # Non-literal repetition, a 3-D result, a
        # size vector mixed with other repetitions,
        # matrix-literal or nested source.
        self.check("a=[1 2;3 4]; m=2; b=repmat(a,m,2);"
                   " r=b(3,1);", 1.0, path="interpreter")
        self.check("a=[1 2]; b=repmat(a,1,1,3);"
                   " r=size(b,3);", 3.0,
                   path="interpreter")
        self.check("a=[1 2]; b=repmat(a,[1 1 3]);"
                   " r=size(b,3);", 3.0,
                   path="interpreter")
        self.check("b=repmat([1 2],2,2); r=b(2,3);",
                   1.0, path="interpreter")
        self.check("a=[1 2];"
                   " b=repmat(repmat(a,2,2),2,2);"
                   " r=b(3,3);", 1.0,
                   path="interpreter")
        self.check("a=[1 2;3 4]; b=repmat(a',2,2);"
                   " r=b(2,1);", 2.0,
                   path="interpreter")
        # A huge empty extent past the compiled
        # dimension cap falls back at run time and
        # the interpreter's shape stands.
        self.check("x=5; b=repmat(x,0,3000000000);"
                   " r=size(b,2)/3000000000;",
                   1.0, path="interpreter")
        # Complex data never enters the real subset.
        value, path = run_aot(
            "a=[3+4i 0]; b=repmat(a,2,2);"
            " r=real(b(1,1));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 3.0)

    def test_errors_stand(self):
        for src in ("b=repmat(); r=1;",
                    "a=[1 2]; b=repmat(a); r=1;",
                    "a=[1 2]; b=repmat(a,-1,2); r=1;",
                    "a=[1 2]; b=repmat(a,1.5,2); r=1;",
                    "a=[1 2]; b=repmat(a,[],2); r=1;",
                    "a=[1 2]; b=repmat(a,[2 2],2); r=1;",
                    "a=[1 2];"
                    " b=repmat(a,4611686018427387904,1);"
                    " r=1;",
                    "x=5;"
                    " b=repmat(x,4611686018427387904,1);"
                    " r=1;",
                    "b=repmat(y,2,2); r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 279 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("a=zeros(40,40);"
               " for i=1:1600,"
               " a(i)=1+(mod(i*7919,1000)-500)/1000000;"
               " end"
               " s=0; for k=1:3000, a(1)=1+k/10000000;"
               " b=repmat(a,2,2);"
               " s=s+b(80,80)+b(41,41); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-repmat279-") as td:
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
        print(f"repmat hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
