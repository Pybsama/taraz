#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for repelem in the AOT subset (step 311).

flip / fliplr / flipud / rot90 already compiled
since step 239 and transpose likewise, so repelem
is the array builtin brought in here: it was the
element-repeat fallback left beside repmat
(step 279). Now b = repelem(a, n) /
repelem(a, nr, nc) and the scalar-source forms
compile, and repelem(a, ...) in a scalar context
compiles only when the repeated result is 1-by-1.

Semantics are the interpreter's, probed before
implementation: each element repeats nr times
down and nc times across, copied bit for bit
(NaN payload and sign, signed zero, Inf). The
one-count form repeats along the vector direction
of a nonempty vector -- a row stays a row, a
column a column, a scalar source giving the
1-by-n row -- and repeats rows only otherwise,
empty shapes included: repelem of 1-by-0 is
n-by-0, of 0-by-3 is 0-by-3, of 3-by-0 is
3n-by-0, of 0-by-1 and 0-by-0 themselves, as the
interpreter's _repelem_builtin has them. Counts
are nonnegative integer literals; in place
computes aside. A fractional, negative,
non-literal or over-large count, a vector of
per-element counts, a third count (the 3-D
repeat), a matrix-literal, nested or string
source, and complex or logical input stay with
the interpreter.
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
class TestAotRepelem311(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it, in which case both paths
        # must carry exactly those bits (the NaN
        # cases below feed repelem a NaN of known
        # sign, so its own copying is what is
        # pinned).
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
        # One count on a row: along the row.
        self.check("a=[1 2 3]; b=repelem(a,2);"
                   " r=b(4)*10+size(b,1)*10+size(b,2);",
                   36.0)
        # One count on a column: down the column.
        self.check("a=[1;2;3]; b=repelem(a,2);"
                   " r=b(5)*10+size(b,1)*10+size(b,2);",
                   91.0)
        # One count on a matrix: rows only.
        self.check("a=[1 2;3 4]; b=repelem(a,2);"
                   " r=b(4,2)*10+size(b,1)*10+size(b,2);",
                   82.0)
        # Two counts: each element nr-by-nc.
        self.check("a=[1 2;3 4]; b=repelem(a,2,3);"
                   " r=b(3,4)*10+size(b,1)*10+size(b,2);",
                   86.0)
        self.check("a=[1 2 3]; b=repelem(a,3,1);"
                   " r=b(3,3)*10+size(b,1)*10+size(b,2);",
                   63.0)
        self.check("a=[1;2]; b=repelem(a,1,4);"
                   " r=b(2,4)*10+size(b,1)*10+size(b,2);",
                   44.0)
        # Count 1 is the identity copy, count 0 the
        # empty shape in the repeated direction.
        self.check("a=[1 2;3 4]; b=repelem(a,1);"
                   " r=b(2,2)*10+size(b,1)*10+size(b,2);",
                   62.0)
        self.check("a=[1 2 3]; b=repelem(a,0);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("a=[1;2]; b=repelem(a,0);"
                   " r=size(b,1)*10+size(b,2);", 1.0)
        self.check("a=[1 2;3 4]; b=repelem(a,0);"
                   " r=size(b,1)*10+size(b,2);", 2.0)
        self.check("a=[1 2;3 4]; b=repelem(a,0,3);"
                   " r=size(b,1)*10+size(b,2);", 6.0)
        self.check("a=[1 2;3 4]; b=repelem(a,2,0);"
                   " r=size(b,1)*10+size(b,2);", 40.0)
        # A 1-by-1 array source is a row for the
        # one-count form.
        self.check("a=[7]; b=repelem(a,3);"
                   " r=b(3)*10+size(b,1)*10+size(b,2);",
                   83.0)

    def test_empty_shapes(self):
        # The one-count form on empty shapes repeats
        # rows only, as the interpreter has it.
        for shape, one, two in (
                ("0,3", 3.0, 9.0), ("3,0", 60.0, 60.0),
                ("1,0", 20.0, 20.0), ("0,1", 1.0, 3.0),
                ("0,0", 0.0, 0.0)):
            self.check(
                f"a=zeros({shape}); b=repelem(a,2);"
                " r=size(b,1)*10+size(b,2);", one)
            self.check(
                f"a=zeros({shape}); b=repelem(a,2,3);"
                " r=size(b,1)*10+size(b,2);", two)
        # The [] literal assignment does not
        # register an array source, so this spelling
        # stays with the interpreter (zeros(0,0)
        # above is the compiled 0-by-0).
        self.check("a=[]; b=repelem(a,2);"
                   " r=size(b,1)*10+size(b,2);", 0.0,
                   path="interpreter")

    def test_scalar_source(self):
        # One count gives the 1-by-n row, two counts
        # the nr-by-nc block, all the element itself.
        self.check("x=7; b=repelem(x,3);"
                   " r=b(3)*10+size(b,1)*10+size(b,2);",
                   83.0)
        self.check("x=7; b=repelem(x,2,3);"
                   " r=b(2,3)*10+size(b,1)*10+size(b,2);",
                   93.0)
        self.check("x=7; b=repelem(x,0);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("x=-0; b=repelem(x,2); r=1/b(2);",
                   -math.inf)

    def test_scalar_context(self):
        # Only a 1-by-1 repeated result compiles.
        self.check("x=5; r=repelem(x,1)+1;", 6.0)
        self.check("x=5; r=repelem(x,1,1)+1;", 6.0)
        self.check("a=[5]; r=repelem(a,1)+1;", 6.0)
        self.check("a=[5]; r=repelem(a,1,1)+1;", 6.0)
        # A wider result stays with the interpreter
        # (the array itself, read at its first
        # element by the result plumbing).
        self.check("x=5; r=repelem(x,2);", 5.0,
                   path="interpreter")
        self.check("a=[5 6]; r=repelem(a,1);", 5.0,
                   path="interpreter")
        self.check("a=[5]; r=repelem(a,2);", 5.0,
                   path="interpreter")
        # An empty repeated result in a scalar
        # context falls back at run time.
        self.check("a=[5]; r=repelem(a,0); r=1;", 1.0,
                   path="interpreter")

    def test_bit_preservation(self):
        # -0, Inf and both NaN signs copy bit for
        # bit through every repeat position.
        self.check("a=[-0 1/0]; b=repelem(a,2);"
                   " r=1/b(2);", -math.inf)
        self.check("a=[-0 1/0]; b=repelem(a,2,2);"
                   " r=b(2,4);", math.inf)
        # The interpreter's 0*(1/0) is the negative
        # NaN; negating it gives the positive one.
        self.check("a=[0*(1/0) 1]; b=repelem(a,3);"
                   " r=b(2);", NEG_NAN)
        self.check("a=[-(0*(1/0)) 1]; b=repelem(a,3);"
                   " r=b(3);", math.nan)
        self.check("a=[1;0*(1/0)]; b=repelem(a,2,2);"
                   " r=b(4,2);", NEG_NAN)

    def test_in_place(self):
        # A = repelem(A, ...) computes aside; the
        # shape may grow or empty in place.
        self.check("a=[1 2 3]; a=repelem(a,2);"
                   " r=a(6)*10+size(a,2);", 36.0)
        self.check("a=[1 2;3 4]; a=repelem(a,2,3);"
                   " r=a(4,6)*10+size(a,1)*10+size(a,2);",
                   86.0)
        self.check("a=[1 2]; a=repelem(a,0);"
                   " r=size(a,1)*10+size(a,2);", 10.0)
        self.check("a=[1;2]; a=repelem(a,3); a=repelem(a,2);"
                   " r=a(12)*10+size(a,1);", 32.0)

    def test_seeded_batch_bitwise(self):
        # 4000 seeded cases in one compiled program:
        # source shapes cycle 0..4 by 0..4 (every
        # empty shape included), the form cycles
        # eight spellings (one count 0/1/3, two
        # counts (2,3)/(0,3)/(3,0), in place, and a
        # scalar source), and the elements are
        # v*2^e with v in -3..3 and e in -2..2, with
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
        # repelem's NaN signs are pinned bitwise
        # above.)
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
            " for c=1:4000"
            " nr=mod(c,5); nc=mod(c*3+1,5);"
            " a=zeros(nr,nc);"
            " for i=1:numel(a)"
            + (value % (("val",) * 9))
            + " a(i)=val; end"
            + (value % (("x",) * 9))
            + " d=mod(c,8);"
              " if d==0, b=repelem(a,0);"
              " elseif d==1, b=repelem(a,1);"
              " elseif d==2, b=repelem(a,3);"
              " elseif d==3, b=repelem(a,2,3);"
              " elseif d==4, b=repelem(a,0,3);"
              " elseif d==5, b=repelem(a,3,0);"
              " elseif d==6, a=repelem(a,2); b=a;"
              " else b=repelem(x,3); end"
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
        print(f"repelem seeded batch: 4000 cases, "
              f"{elements} elements folded, "
              f"hashes equal")
        self.assertGreater(elements, 20000)

    def test_shadowing_keeps_interpreter_meaning(self):
        # A user function named repelem is the local
        # function, in both paths; an array named
        # repelem is indexing.
        self.check("r=repelem(3);\n"
                   "function y=repelem(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("repelem=[7 8]; r=repelem(2);", 8.0)
        # Inside a user function, on a local array.
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " a=[x x+1]; b=repelem(a,2);"
                   " y=b(3);\nend\n", 3.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested repelem, a bare statement and
        # disp of it are not the assignment form.
        self.check("a=[1 2]; r=sum(repelem(a,2));", 6.0,
                   path="interpreter")
        self.check("a=[1 2]; disp(repelem(a,2)); r=1;",
                   1.0, path="interpreter")
        self.check("a=[1 2]; repelem(a,2); r=1;", 1.0,
                   path="interpreter")
        # A vector of per-element counts, a
        # non-literal count and a matrix-literal
        # source stay with the interpreter.
        self.check("a=[1 2 3]; b=repelem(a,[2 0 1]);"
                   " r=numel(b)*10+b(3);", 33.0,
                   path="interpreter")
        self.check("a=[1 2]; k=2; b=repelem(a,k);"
                   " r=b(3);", 2.0, path="interpreter")
        self.check("b=repelem([1 2],2); r=b(3);", 2.0,
                   path="interpreter")
        self.check("b=repelem(5,2); r=b(2);", 5.0,
                   path="interpreter")
        # Complex and logical input never enter the
        # real subset.
        self.check("a=[1+2i 3]; b=repelem(a,2);"
                   " r=real(b(3));", 3.0,
                   path="interpreter")
        self.check("a=[true false]; b=repelem(a,2);"
                   " r=b(3);", 0.0, path="interpreter")

    def test_errors_stand(self):
        for src in ("a=[1 2]; b=repelem(a); r=1;",
                    "a=[1 2]; b=repelem(a,-1); r=1;",
                    "a=[1 2]; b=repelem(a,1.5); r=1;",
                    "a=[1 2]; b=repelem(a,1/0); r=1;",
                    "a=[1 2]; b=repelem(a,0/0); r=1;",
                    "a=[1 2;3 4]; b=repelem(a,1,1,1);"
                    " r=1;",
                    "a=[1 2]; b=repelem(a,'x'); r=1;",
                    "b=repelem(y,2); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; the
        # results agree bit for bit first. Before
        # step 311 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("a=zeros(100,100);"
               " for i=1:numel(a), a(i)=i; end"
               " s=0; for k=1:1000,"
               " b=repelem(a,2,3);"
               " s=s+b(200,300)+b(1,1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-repelem311-") as td:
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
        print(f"repelem hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
