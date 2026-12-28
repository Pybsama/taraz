#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cat / horzcat / vertcat in the AOT
subset (step 315).

cumsum / cumprod already compiled since steps
163/167, diff since 171 and flip / fliplr /
flipud since 239, so concatenation is the array
builtin brought in here: it was the join left
beside repmat (step 279) and repelem (step 311).
Now b = cat(1, a, b, ...) / cat(2, a, b, ...) /
horzcat(a, b, ...) / vertcat(a, b, ...) and the
scalar-operand forms compile, and the name in a
scalar context compiles only when the joined
result is 1-by-1.

Semantics are the interpreter's, probed before
implementation: parts join along the one
dimension, copied bit for bit (NaN payload and
sign, signed zero, Inf), a scalar part is 1-by-1,
an empty part of any empty shape contributes
nothing and its other extent is not checked, and
all-empty parts give 0-by-0, as the interpreter's
_cat_builtin has them. The non-empty parts must
agree on the other extent; a mismatch, and a
joined extent past the compiled dimension cap,
fall back at run time so the interpreter's own
answer or error stands. In place computes aside.
cat along dim 3 or more (a 3-D result), a
fractional, zero, negative or non-literal
dimension, no part, a matrix-literal, nested,
string or expression part, and complex or
logical input stay with the interpreter.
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
class TestAotCat315(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it, in which case both paths
        # must carry exactly those bits (the NaN
        # cases below feed cat a NaN of known sign,
        # so its own copying is what is pinned).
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
        # Horizontal join of a matrix and a column.
        self.check("a=[1 2;3 4]; b=[5;6];"
                   " c=horzcat(a,b);"
                   " r=c(2,3)*10+size(c,1)*10+size(c,2);",
                   83.0)
        # Vertical join of a matrix and a row.
        self.check("a=[1 2;3 4]; b=[5 6];"
                   " c=vertcat(a,b);"
                   " r=c(3,2)*10+size(c,1)*10+size(c,2);",
                   92.0)
        # cat with a literal dimension, both ways.
        self.check("a=[1 2]; b=[3 4]; c=cat(2,a,b);"
                   " r=c(4)*10+size(c,1)*10+size(c,2);",
                   54.0)
        self.check("a=[1 2]; b=[3 4]; c=cat(1,a,b);"
                   " r=c(2,1)*10+size(c,1)*10+size(c,2);",
                   52.0)
        # Three and more parts, repeated part.
        self.check("a=[1 2]; b=[3 4];"
                   " c=horzcat(a,b,a,b); r=c(7)*10+size(c,2);",
                   38.0)
        self.check("a=[1;2]; c=vertcat(a,a,a);"
                   " r=c(5)*10+size(c,1);", 16.0)
        self.check("c=cat(2,5,6,7);"
                   " r=c(3)*10+size(c,2);", 73.0)
        self.check("c=cat(1,5,6);"
                   " r=c(2)*10+size(c,1);", 62.0)
        # A single part is the copy itself.
        self.check("a=[1 2;3 4]; c=horzcat(a);"
                   " r=c(2,2)*10+size(c,1)*10+size(c,2);",
                   62.0)
        self.check("a=[1 2]; c=cat(2,a); r=c(2);", 2.0)
        # Scalar parts are 1-by-1: a literal, a
        # scalar variable, a signed literal.
        self.check("a=[1 2]; c=horzcat(a,3); r=c(3);",
                   3.0)
        self.check("x=5; a=[1 2]; c=horzcat(x,a);"
                   " r=c(1)*10+c(3);", 52.0)
        self.check("a=[1;2]; c=vertcat(a,-0); r=1/c(3);",
                   -math.inf)
        self.check("x=7; c=vertcat(x,x);"
                   " r=c(2)*10+size(c,1);", 72.0)

    def test_empty_parts(self):
        # An empty part contributes nothing and its
        # other extent is not checked: a 0-by-3
        # beside a 1-by-2 row, a 3-by-0 above a
        # 2-by-1 column.
        self.check("a=zeros(0,3); b=[1 2];"
                   " c=horzcat(a,b);"
                   " r=c(2)*10+size(c,1)*10+size(c,2);",
                   32.0)
        self.check("a=zeros(3,0); b=[1;2];"
                   " c=vertcat(a,b);"
                   " r=c(2)*10+size(c,1)*10+size(c,2);",
                   41.0)
        self.check("a=zeros(0,3); b=[1 2];"
                   " c=horzcat(b,a,b); r=c(4)*10+size(c,2);",
                   24.0)
        # All-empty parts give 0-by-0, whatever
        # their shapes and the dimension.
        for shape_a, shape_b in (("0,3", "0,2"),
                                 ("2,0", "3,0"),
                                 ("0,3", "2,0"),
                                 ("0,0", "0,0")):
            for form in ("horzcat(a,b)", "vertcat(a,b)",
                         "cat(1,a,b)", "cat(2,a,b)"):
                self.check(
                    f"a=zeros({shape_a});"
                    f" b=zeros({shape_b});"
                    f" c={form};"
                    " r=size(c,1)*10+size(c,2);", 0.0)
        # One empty part alone is likewise 0-by-0.
        self.check("a=zeros(0,3); c=horzcat(a);"
                   " r=size(c,1)*10+size(c,2);", 0.0)
        self.check("a=zeros(3,0); c=vertcat(a);"
                   " r=size(c,1)*10+size(c,2);", 0.0)

    def test_scalar_context(self):
        # Only a 1-by-1 joined result compiles: one
        # 1-by-1 non-empty part, empty parts
        # contributing nothing.
        self.check("r=horzcat(5)+1;", 6.0)
        self.check("a=[5]; r=vertcat(a)+1;", 6.0)
        self.check("a=zeros(0,0); r=horzcat(a,5)+1;",
                   6.0)
        self.check("a=zeros(0,3); b=[7];"
                   " r=cat(2,a,b)+1;", 8.0)
        self.check("a=[5]; b=[6];"
                   " r=horzcat(a)+vertcat(b);", 11.0)
        # A wider result stays with the interpreter
        # (the array itself, read at its first
        # element by the result plumbing).
        self.check("a=[5 6]; r=horzcat(a);", 5.0,
                   path="interpreter")
        self.check("r=horzcat(5,6);", 5.0,
                   path="interpreter")
        # An all-empty result in a scalar context
        # falls back at run time.
        self.check("a=zeros(0,0); r=horzcat(a); r=1;",
                   1.0, path="interpreter")

    def test_bit_preservation(self):
        # -0, Inf and both NaN signs copy bit for
        # bit through every joined position.
        self.check("a=[-0 1/0]; b=[2];"
                   " c=horzcat(a,b); r=1/c(1);",
                   -math.inf)
        self.check("a=[-0;1/0]; b=[2;3];"
                   " c=horzcat(a,b); r=c(1,2);", 2.0)
        self.check("a=[-0;1/0]; c=vertcat(a,a);"
                   " r=1/c(3);", -math.inf)
        # The interpreter's 0*(1/0) is the negative
        # NaN; negating it gives the positive one.
        self.check("a=[0*(1/0) 1]; b=[2];"
                   " c=horzcat(a,b); r=c(1);", NEG_NAN)
        self.check("a=[-(0*(1/0)) 1]; b=[2];"
                   " c=cat(2,b,a); r=c(2);", math.nan)
        self.check("a=[1;0*(1/0)]; c=vertcat(a,a);"
                   " r=c(4);", NEG_NAN)

    def test_in_place(self):
        # A = horzcat(A, ...) computes aside; the
        # shape may grow or empty in place.
        self.check("a=[1 2]; a=horzcat(a,a);"
                   " r=a(4)*10+size(a,2);", 24.0)
        self.check("a=[1 2;3 4]; b=[5;6];"
                   " a=horzcat(a,b);"
                   " r=a(2,3)*10+size(a,2);", 63.0)
        self.check("a=[1 2]; b=[3 4];"
                   " a=vertcat(a,b); a=vertcat(a,a);"
                   " r=a(4,2)*10+size(a,1);", 44.0)
        self.check("a=[1 2]; e=zeros(0,3);"
                   " a=horzcat(e);"
                   " r=size(a,1)*10+size(a,2);", 0.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # source shapes cycle 0..4 by 0..4 (every
        # empty shape included), the form cycles
        # eight spellings (horzcat / vertcat with a
        # second part sized to join, cat(2, empty,
        # a), cat(1, a, empty), horzcat(a,a,a),
        # vertcat(a,a), in place, and cat(1, x, x)
        # on a scalar), and the elements are v*2^e
        # with v in -3..3 and e in -2..2, with
        # Inf/-Inf, both NaN signs, -0, +/-1e308 and
        # 5e-324 injected. The shape and every
        # element are folded into two modular hashes
        # by an exact code: sign, exponent and the
        # 53-bit significand extracted by exact
        # power-of-two scaling, so a one-position or
        # one-bit difference anywhere changes the
        # hash. Equal hashes, equal element count
        # and equal disp output against the
        # interpreter. (The NaN code is sign-blind;
        # cat's NaN signs are pinned bitwise above.)
        def fold(var):
            return (
                f" h1=mod(h1*1000003+size({var},1)*100"
                f"+size({var},2),2147483647);"
                f" h2=mod(h2*999983+size({var},1)*100"
                f"+size({var},2),1000000007);"
                f" for k=1:numel({var})"
                f" x={var}(k);"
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
            " v=0; t=0; e=0; nr=0; nc=0; d=0;"
            " a=zeros(1,1); b=zeros(1,1);"
            " g=zeros(1,1); q=zeros(0,3);"
            " for c=1:4000"
            " nr=mod(c,5); nc=mod(c*3+1,5);"
            " d=mod(c,8);"
            " a=zeros(nr,nc);"
            " for i=1:numel(a)"
            + (value % (("val",) * 9))
            + " a(i)=val; end"
              " if d==0, g=zeros(nr,mod(c,4));"
              " elseif d==1, g=zeros(mod(c,4),nc);"
              " else g=zeros(1,1); end"
              " for i=1:numel(g)"
            + (value % (("val",) * 9))
            + " g(i)=val; end"
            + (value % (("x",) * 9))
            + " if d==0, b=horzcat(a,g);"
              " elseif d==1, b=vertcat(a,g);"
              " elseif d==2, b=cat(2,q,a);"
              " elseif d==3, b=cat(1,a,q);"
              " elseif d==4, b=horzcat(a,a,a);"
              " elseif d==5, b=vertcat(a,a);"
              " elseif d==6, a=horzcat(a,a); b=a;"
              " else b=cat(1,x,x); end"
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
        print(f"cat seeded batch: 4000 cases, "
              f"{elements} elements folded, "
              f"hashes equal")
        self.assertGreater(elements, 20000)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named horzcat is the local
        # function, in both paths; an array named
        # horzcat is indexing.
        self.check("r=horzcat(3);\n"
                   "function y=horzcat(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("horzcat=[7 8]; r=horzcat(2);", 8.0)
        # Inside a user function, on local arrays.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x x+1]; b=horzcat(a,a);"
                   " y=b(4);\nend\n", 3.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested cat, a bare statement and disp of
        # a wide join are not the assignment form.
        self.check("a=[1 2]; b=[3 4];"
                   " r=sum(horzcat(a,b));", 10.0,
                   path="interpreter")
        self.check("a=[1 2]; disp(horzcat(a,a)); r=1;",
                   1.0, path="interpreter")
        self.check("a=[1 2]; horzcat(a,a); r=1;", 1.0,
                   path="interpreter")
        # cat along dim 3 (a 3-D stack), a
        # non-literal dimension, a matrix-literal
        # or expression part stay with the
        # interpreter.
        self.check("a=[1 2;3 4]; c=cat(3,a,a);"
                   " r=size(c,3);", 2.0,
                   path="interpreter")
        self.check("a=[1 2]; d=2; c=cat(d,a,a);"
                   " r=c(4);", 2.0, path="interpreter")
        self.check("a=[1 2]; c=horzcat(a,[3 4]);"
                   " r=c(4);", 4.0, path="interpreter")
        self.check("a=[1 2]; c=horzcat(a,a+1);"
                   " r=c(4);", 3.0, path="interpreter")
        self.check("c=horzcat('ab','cd'); r=numel(c);",
                   4.0, path="interpreter")
        # Complex and logical input never enter the
        # real subset.
        self.check("a=[1+2i 3]; b=[4];"
                   " c=horzcat(a,b); r=real(c(3));", 4.0,
                   path="interpreter")
        self.check("a=[true false]; b=[true];"
                   " c=horzcat(a,b); r=c(3);", 1.0,
                   path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2]; b=[3 4 5];"
                    " c=vertcat(a,b); r=1;",
                    "a=[1;2]; b=[3;4;5];"
                    " c=horzcat(a,b); r=1;",
                    "x=5; a=[1;2]; c=horzcat(x,a); r=1;",
                    "c=horzcat(); r=1;",
                    "c=vertcat(); r=1;",
                    "c=cat(); r=1;",
                    "c=cat(2); r=1;",
                    "a=[1 2]; c=cat(0,a,a); r=1;",
                    "a=[1 2]; c=cat(-1,a,a); r=1;",
                    "a=[1 2]; c=cat(1.5,a,a); r=1;",
                    "c=horzcat(y,2); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 315 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(100,100); b=zeros(100,100);"
               " for i=1:numel(a), a(i)=i; b(i)=i; end"
               " s=0; for k=1:1000,"
               " c=horzcat(a,b);"
               " s=s+c(100,200)+c(1,1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cat315-") as td:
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
        print(f"cat hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
