#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for padarray in the AOT subset
(step 331).

The name was not in aot.py before this step
(tril / triu, flip / fliplr / flipud / rot90,
kron, repmat, reshape and sort already
compiled; blkdiag entered at 327). Now
b = padarray(a, padsize[, extra[, extra]]) and
the scalar-source forms compile, and the name
in a scalar context compiles only when the
result is 1-by-1.

Semantics are the interpreter's, probed before
implementation: padsize is a nonnegative
integer literal k (k-by-k) or a one- or
two-element literal [pr pc] / [pr; pc] read in
its ravel order, a lone element doubling; the
result adds pr rows and pc columns on each
side for 'both' (the default), before for
'pre' and after for 'post'; the extras are
read in its loop order, a direction string
setting the direction and anything else the
method, the later reading of each kind
standing, and a superseded constant still
validated; constant padding is the padval
(default +0) bit for bit, signed zero
included, 'replicate' clamps to the edge,
'circular' wraps, and 'symmetric' mirrors
without repeating the edge element, every
copied element a bit copy. In place computes
aside. An empty or NaN / Inf source and a
NaN / Inf or non-scalar padval fall back at
run time so the interpreter's error stands, as
do a fractional, negative, non-literal or
three-element padsize, a matrix-literal source
or padval, a nested, string or expression
source, an unknown or case-variant flag, and
complex or logical input.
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
class TestAotPadarray331(unittest.TestCase):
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

    def test_assignment_forms(self):
        # Default: constant +0 on both sides.
        self.check("a=[1 2;3 4]; b=padarray(a,[1 1]);"
                   " r=b(2,2)*1000+b(1,1)*100"
                   "+size(b,1)*10+size(b,2);", 1044.0)
        # A scalar padsize pads both extents; a
        # lone [k] doubles; [pr; pc] reads in
        # ravel order.
        self.check("a=[1 2]; b=padarray(a,1);"
                   " r=size(b,1)*10+size(b,2);", 34.0)
        self.check("a=[1 2]; b=padarray(a,[2]);"
                   " r=size(b,1)*10+size(b,2);", 56.0)
        self.check("a=[1 2]; b=padarray(a,[1;2]);"
                   " r=size(b,1)*10+size(b,2);", 36.0)
        # Replicate, pre only: the edge repeats.
        self.check("a=[1 2;3 4];"
                   " b=padarray(a,[1 2],'replicate','pre');"
                   " r=b(3,4)*10+b(1,1);", 41.0)
        # Symmetric mirrors without repeating the
        # edge: [1 2 3] pads to [3 2 1 2 3 2 1].
        self.check("a=[1 2 3];"
                   " b=padarray(a,[0 2],'symmetric');"
                   " r=b(1,1)*100+b(1,7);", 301.0)
        # Symmetric past the extent keeps
        # reflecting with period 2*(n-1).
        self.check("a=[1 2 3];"
                   " b=padarray(a,[0 5],'symmetric');"
                   " r=b(1,1)*100+b(1,13);", 202.0)
        # Circular wraps, post only.
        self.check("a=[1 2 3];"
                   " b=padarray(a,2,'circular','post');"
                   " r=b(3,5)*10+size(b,1)*100+size(b,2);",
                   325.0)
        # A scalar source, replicated.
        self.check("x=5; b=padarray(x,[1 2],'replicate');"
                   " r=b(3,5)*10+size(b,1);", 53.0)
        # Constant padval from a scalar variable,
        # direction string first (the interpreter's
        # loop reads the extras in either order).
        self.check("a=[1 2]; v=7;"
                   " b=padarray(a,[0 1],'pre',v);"
                   " r=b(1,1)*100+b(1,3);", 702.0)
        # The later reading of each kind stands:
        # ('pre','post') is 'post', and
        # ('replicate',7) is the constant 7.
        self.check("a=[1 2];"
                   " b=padarray(a,[0 1],'pre','post');"
                   " r=b(1,3)*10+b(1,1);", 1.0)
        self.check("a=[1 2];"
                   " b=padarray(a,[0 1],'replicate',7);"
                   " r=b(1,1);", 7.0)
        # A 1-by-1 array padval, also when it
        # names the target (the old value reads).
        self.check("a=[1 2]; v=[7];"
                   " b=padarray(a,[0 1],v); r=b(1,1);",
                   7.0)
        self.check("a=[1 2]; b=[7];"
                   " b=padarray(a,[0 1],b);"
                   " r=b(1,1)*10+size(b,2);", 74.0)
        # Signed zero: the padval is a bit copy,
        # the default padding is +0, and a
        # replicated -0 source stays -0 (1/x reads
        # the sign).
        self.check("x=5; b=padarray(x,[1 0],-0);"
                   " r=1/b(1,1);", float("-inf"))
        self.check("x=5; b=padarray(x,[1 0]);"
                   " r=1/b(1,1);", float("inf"))
        self.check("x=-0; b=padarray(x,[1 1],'replicate');"
                   " r=1/b(1,1);", float("-inf"))
        # Zero pad is the identity copy, shape kept.
        self.check("a=[1 2 3]; b=padarray(a,[0 0],7);"
                   " r=b(1,3)*10+size(b,2);", 33.0)

    def test_scalar_context(self):
        # Only a 1-by-1 result compiles in a
        # scalar context.
        self.check("x=5; r=padarray(x,[0 0])+1;", 6.0)
        self.check("a=[5]; r=padarray(a,[0 0])+1;", 6.0)
        # A wider result is an array: the whole
        # program falls back.
        self.check("x=5; r=padarray(x,[0 1]);", 0.0,
                   path="interpreter")
        self.check("a=[1 2]; r=padarray(a,[0 0]);", 1.0,
                   path="interpreter")

    def test_in_place(self):
        self.check("a=[1 2];"
                   " a=padarray(a,[1 1],'replicate');"
                   " r=a(1,1)*10+a(3,4);", 12.0)
        self.check("a=[1 2;3 4]; a=padarray(a,[1 0],9);"
                   " r=a(1,1)*10+a(2,1);", 91.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled
        # program: the form cycles eight spellings
        # (constant both, replicate, symmetric
        # pre past the extent, circular post with
        # a scalar padsize, a variable padval, in
        # place, a scalar source, direction-first
        # constant), source shapes cycle through
        # 1..4 extents (a 1 extent exercises the
        # symmetric n=1 reading), and the values
        # are v*2^e with v in -3..3 and e in
        # -2..2, with -0, +/-1e308 and 5e-324
        # injected (NaN/Inf stay out: they fall
        # back). The shape and every element are
        # folded into two modular hashes by the
        # exact code of step 319, so a
        # one-position or one-bit difference
        # anywhere changes the hash. Equal hashes
        # and equal element count against the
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
            " if t==4, %s=-0;"
            " elseif t==5, %s=1e308;"
            " elseif t==6, %s=-1e308;"
            " elseif t==7, %s=5e-324; end")
        src = (
            "s=987654321; h1=0; h2=0; el=0;"
            " code=0; sg=0; ex=0; mant=0; x=0;"
            " v=0; t=0; e=0; d=0; w=0;"
            " a=zeros(1,1); out=zeros(1,1);"
            " for cc=1:4000"
            " d=mod(cc,8);"
            " a=zeros(1+mod(cc,4),1+mod(cc*3,4));"
            " for i=1:numel(a)"
            + (value % (("a(i)",) * 5)) +
            " end"
            + (value % (("w",) * 5)) +
            " if d==0, out=padarray(a,[1 2]);"
            " elseif d==1, out=padarray(a,[2 0],'replicate');"
            " elseif d==2, out=padarray(a,[0 3],'symmetric','pre');"
            " elseif d==3, out=padarray(a,2,'circular','post');"
            " elseif d==4, out=padarray(a,[3 1],w);"
            " elseif d==5, a=padarray(a,[1 1],'symmetric'); out=a;"
            " elseif d==6, out=padarray(w,[1 2],'circular');"
            " else out=padarray(a,[2 2],'pre',w); end"
            " el=el+numel(out);"
            + fold("out") +
            " end"
            " r=h1+h2/1e9+el/1e15;"
            " disp(h1); disp(h2); disp(el);")
        value_aot, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"]
                       .ravel()[0])
        self.assertEqual(bits(value_aot), bits(interp))

    def test_shadowing_keeps_interpreter_meaning(self):
        self.check("r=padarray(3,[0 0]);\n"
                   "function y=padarray(x,p)\n"
                   " y=x+10;\nend\n", 13.0,
                   path="interpreter")
        self.check("padarray=[7 8];"
                   " r=padarray(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x;x+1];"
                   " b=padarray(a,[1 0],'circular');"
                   " y=b(1,1)*10+b(4,1);\nend\n", 32.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested call, a bare statement and disp
        # of a wide result are not the assignment
        # form.
        self.check("a=[1 2]; r=sum(sum(padarray(a,[1 1])));",
                   3.0, path="interpreter")
        self.check("a=[1 2]; disp(padarray(a,[1 1])); r=1;",
                   1.0, path="interpreter")
        self.check("a=[1 2]; padarray(a,[1 1]); r=1;", 1.0,
                   path="interpreter")
        # A matrix-literal source or padval, a
        # variable padsize, a three-element
        # padsize (the interpreter ignores the
        # rest), an expression padval and a
        # case-variant flag stay with the
        # interpreter.
        self.check("b=padarray([1 2],[1 1]); r=b(2,2);",
                   1.0, path="interpreter")
        self.check("a=[1 2]; b=padarray(a,[0 1],[7]);"
                   " r=b(1,1);", 7.0, path="interpreter")
        self.check("a=[1 2]; p=[1 1]; b=padarray(a,p);"
                   " r=size(b,1);", 3.0,
                   path="interpreter")
        self.check("a=[1 2]; b=padarray(a,[1 1 9]);"
                   " r=size(b,1);", 3.0,
                   path="interpreter")
        self.check("a=[1 2]; v=7;"
                   " b=padarray(a,[0 1],v+1); r=b(1,1);",
                   8.0, path="interpreter")
        self.check("a=[1 2]; b=padarray(a,[0 1],'PRE');"
                   " r=b(1,1);", 0.0, path="interpreter")
        # Logical input never enters the real
        # subset.
        self.check("a=[true false]; b=padarray(a,[0 1]);"
                   " r=b(1,2);", 1.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2]; b=padarray(a); r=1;",
                    "a=[1 2]; b=padarray(a,[0 1],'bogus');"
                    " r=1;",
                    "a=[1 2]; b=padarray(a,[-1 1]); r=1;",
                    "a=[1 2]; b=padarray(a,[0.5 1]); r=1;",
                    "a=[]; b=padarray(a,[1 1]); r=1;",
                    "a=zeros(0,3); b=padarray(a,[1 1]);"
                    " r=1;",
                    "a=[1 1/0]; b=padarray(a,[0 1]); r=1;",
                    "a=[1 2]; v=0/0;"
                    " b=padarray(a,[0 1],v); r=1;",
                    "a=[1 2]; v=0/0;"
                    " b=padarray(a,[0 1],v,'replicate');"
                    " r=1;",
                    "a=[1 2]; v=[7 8];"
                    " b=padarray(a,[0 1],v); r=1;",
                    "b=padarray('ab',[1 1]); r=1;",
                    "b=padarray({1},[1 1]); r=1;",
                    "b=padarray(y,[1 1]); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 331 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(20,20);"
               " for i=1:numel(a), a(i)=i; end"
               " t=0; for k=1:2000,"
               " b=padarray(a,[10 10],'symmetric');"
               " t=t+b(1,1)+b(40,40)+b(11,11);"
               " end r=t;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-padarray331-") as td:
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
        print(f"padarray hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
