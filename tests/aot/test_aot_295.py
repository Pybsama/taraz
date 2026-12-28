#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for linspace in the AOT subset (step 295).

diff/gradient/cumsum/cumprod/prod/sort already
compile; linspace was the common fallback left:
`b = linspace(0, 1, 5); r = b(3);` and its kin all
fell back to the interpreter. Now the assignment
b = linspace(lo, hi) (100 points) /
linspace(lo, hi, n) with scalar-expression
endpoints and count compiles, and
linspace(lo, hi, n) in a scalar context compiles
only when floor(n) is 1, the single point being hi.

Semantics are the interpreter's, probed before
implementation and replicated exactly: the
long-double formula lo + (hi-lo) * (i/(n-1))
rounded to double per point with the endpoints
then forced bit for bit (linspace(-1e308, 1e308, 3)
is [-1e308 0 1e308], a -0 endpoint keeps its sign
while the interior zero is +0, Inf/NaN endpoints
propagate with the interpreter's NaN signs), a
non-integer n floors, n <= 0 is the empty 1-by-0,
n = 1 is hi alone. The arguments evaluate left to
right before the target is resized, so
b = linspace(b(1), b(3), numel(b)) reads the old b.
A non-finite or over-large n falls back at run time
so the interpreter's error stands, as do a wrong
argument count, an array/string/complex/logical
endpoint or count, a nested linspace (sum of it,
disp of it), a scalar target retyped as the row,
and datetime/duration endpoints.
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
class TestAotLinspace295(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        # Bitwise; a NaN result checks as NaN unless
        # expected pins it, in which case both paths
        # must carry exactly those bits (the sign of
        # a NaN created by 0/0 itself already differs
        # between the paths, pre-existing and not this
        # step's; the NaN cases below feed linspace a
        # NaN of known sign, 0*(1/0), so its own
        # propagation is what is pinned).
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
            self.assertEqual(bits(value), bits(expected),
                             src)

    def test_assignment_forms(self):
        self.check("b=linspace(0,1,5); r=b(3);", 0.5)
        self.check("b=linspace(0,1,5);"
                   " r=b(1)*10+b(5)+numel(b);", 6.0)
        # The default count is 100, endpoints exact.
        self.check("b=linspace(0,1);"
                   " r=numel(b)+b(1)+b(100);", 101.0)
        self.check("b=linspace(2,4); r=b(100);", 4.0)
        # Descending, equal endpoints, expression and
        # variable endpoints and count, pi.
        self.check("b=linspace(9,2,4); r=b(2);")
        self.check("b=linspace(5,5,4); r=b(3);", 5.0)
        self.check("x=3; b=linspace(x,x+1,x*2); r=b(6);",
                   4.0)
        self.check("b=linspace(0,pi,3); r=b(2);")
        self.check("a=[2 4]; b=linspace(a(1),a(2),3);"
                   " r=b(2);", 3.0)
        # The result feeds other compiled forms.
        self.check("b=linspace(0,1,3); r=sum(b);", 1.5)
        self.check("b=linspace(0,1,3); c=b+1; r=c(2);",
                   1.5)
        self.check("b=linspace(0,1,3); c=b'; r=c(2);",
                   0.5)
        self.check("b=linspace(0,1,3);"
                   " r=size(b,1)*10+size(b,2);", 13.0)
        # disp of the row.
        src = "b=linspace(0,1,3); disp(b); r=b(3);"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value), bits(1.0))
        self.assertEqual(out.getvalue().splitlines(),
                         "\n".join(run_source(src).output)
                         .splitlines())

    def test_count_forms(self):
        # n = 1 is hi alone, whatever lo is.
        self.check("b=linspace(2,9,1); r=b(1);", 9.0)
        self.check("b=linspace(2,9,1.9);"
                   " r=b(1)+numel(b);", 10.0)
        # A non-integer n floors.
        self.check("b=linspace(2,9,3.9); r=numel(b);",
                   3.0)
        self.check("k=4.7; b=linspace(0,3,k);"
                   " r=numel(b)+b(4);", 7.0)
        # n <= 0 is the empty 1-by-0, literal, floored
        # and runtime counts alike.
        self.check("b=linspace(2,9,0);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("b=linspace(2,9,-3);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("b=linspace(2,9,-0.5);"
                   " r=size(b,1)*10+size(b,2);", 10.0)
        self.check("k=-2; b=linspace(2,9,k);"
                   " r=numel(b);", 0.0)
        self.check("b=linspace(2,9,0); disp(b); r=1;",
                   1.0)

    def test_scalar_context(self):
        # Only floor(n) == 1 is 1-by-1, and it is hi.
        # (A bare assignment is the row assignment
        # above even at n = 1, as zeros(1,1) is an
        # array; the scalar form is expression
        # position.)
        self.check("r=linspace(0,9,1)+1;", 10.0)
        self.check("r=linspace(0,9,1.9)+0;", 9.0)
        self.check("b=linspace(0,9,1); r=b(1);", 9.0)
        self.check("k=1.9; r=linspace(0,9,k)+1;", 10.0)
        self.check("x=7; r=linspace(x,9,1)+0;", 9.0)
        # A literal count other than 1.x, the default
        # count, and a runtime count that is not 1.x
        # stay with the interpreter (the row itself).
        self.check("r=linspace(0,9,5);", 0.0,
                   path="interpreter")
        self.check("r=linspace(0,9);", 0.0,
                   path="interpreter")
        self.check("k=5; r=linspace(0,9,k);", 0.0,
                   path="interpreter")

    def test_extreme_endpoints(self):
        # The long-double formula: no overflow at the
        # extremes, the exact midpoint, subnormals and
        # one-ulp spans rounding as the interpreter.
        self.check("b=linspace(-1e308,1e308,3); r=b(2);",
                   0.0)
        self.check("b=linspace(1e308,-1e308,3); r=b(2);",
                   0.0)
        self.check("b=linspace(-1e308,1e308,3); r=b(1);",
                   -1e308)
        self.check("b=linspace(5e-324,0,3); r=b(2);",
                   0.0)
        self.check("b=linspace(5e-324,0,3); r=b(1);",
                   5e-324)
        self.check("b=linspace(1,1+2^-52,3); r=b(2);",
                   1.0)
        self.check("b=linspace(1e16,1e16+2,3); r=b(2);")
        self.check("b=linspace(-1e300,1e300,7); r=b(4);",
                   0.0)

    def test_nan_inf_signed_zero(self):
        # Endpoints forced bit for bit: a -0 endpoint
        # keeps its sign, the interior zero is +0.
        self.check("b=linspace(-0,0,3); r=1/b(1);",
                   -math.inf)
        self.check("b=linspace(-0,0,3); r=1/b(2);",
                   math.inf)
        self.check("b=linspace(0,-0,3); r=1/b(3);",
                   -math.inf)
        self.check("b=linspace(-0,-0,3); r=1/b(2);",
                   math.inf)
        self.check("b=linspace(-0,-0,3); r=1/b(3);",
                   -math.inf)
        # Inf endpoints: the interior follows the
        # formula, NaN signs included.
        self.check("b=linspace(1/0,2,3); r=b(2);",
                   -math.nan)
        self.check("b=linspace(-1/0,2,3); r=b(2);",
                   -math.nan)
        self.check("b=linspace(1,1/0,3); r=b(2);",
                   math.inf)
        self.check("b=linspace(1,-1/0,3); r=b(2);",
                   -math.inf)
        self.check("b=linspace(1/0,1/0,3); r=b(2);",
                   -math.nan)
        self.check("b=linspace(1/0,-1/0,3); r=b(2);",
                   -math.nan)
        # NaN endpoints of known sign (0*(1/0) is the
        # negative NaN in both paths): the sign
        # propagates to the interior and the forced
        # endpoint alike.
        self.check("x=0*(1/0); b=linspace(x,1,3);"
                   " r=b(1);", -math.nan)
        self.check("x=0*(1/0); b=linspace(x,1,3);"
                   " r=b(2);", -math.nan)
        self.check("x=0*(1/0); b=linspace(-x,1,3);"
                   " r=b(2);", math.nan)
        self.check("x=0*(1/0); b=linspace(0,x,3);"
                   " r=b(2);", -math.nan)
        self.check("x=0*(1/0); b=linspace(0,-x,3);"
                   " r=b(3);", math.nan)
        self.check("x=0*(1/0); b=linspace(0,1,3);"
                   " r=b(1);", 0.0)

    def test_in_place_and_reassignment(self):
        # The arguments read the old target before it
        # is resized.
        self.check("b=[10 20 30];"
                   " b=linspace(b(1),b(3),numel(b));"
                   " r=b(2);", 20.0)
        self.check("b=linspace(0,1,5);"
                   " b=linspace(b(5),b(1),3); r=b(2);",
                   0.5)
        # Reassignment in a hot loop, shapes moving
        # through empty and back.
        self.check("s=0; for k=1:50,"
                   " b=linspace(0,k,mod(k,7));"
                   " s=s+numel(b);"
                   " if numel(b)>0, s=s+b(numel(b)); end"
                   " end r=s;")
        self.check("for k=1:3, b=linspace(0,k,k+1);"
                   " end r=b(4);", 3.0)
        # A scalar target retyped as the row stays
        # with the interpreter, as zeros has it.
        self.check("x=5; x=linspace(x,9,3); r=x(2);",
                   7.0, path="interpreter")

    def test_seeded_batch_bitwise(self):
        # 3000 seeded cases in one compiled program:
        # the form cycles four spellings (runtime
        # count -2..12, the default 100, reversed
        # endpoints, and the scalar-context 1.x
        # count), the endpoints are v*2^e with v in
        # -3..3 and e in -2..2, with Inf/-Inf, both
        # NaN signs, -0, +/-1e308 and 5e-324 injected.
        # The shape and every element of the result
        # are folded into two modular hashes by an
        # exact code: sign, exponent and the 53-bit
        # significand extracted by exact power-of-two
        # scaling, so a one-position or one-bit
        # difference anywhere in the 3000 results
        # changes the hash. Equal hashes and equal
        # disp output against the interpreter. (The
        # NaN code is sign-blind; linspace's NaN
        # signs are pinned bitwise above.)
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
        endpoint = (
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
            "s=987654321; h1=0; h2=0;"
            " code=0; sg=0; ex=0; mant=0; x=0; mm=0;"
            " lo=0; hi=0; v=0; t=0; e=0; n=0;"
            " for c=1:3000"
            + (endpoint % (("lo",) * 9))
            + (endpoint % (("hi",) * 9))
            + " n=mod(c,15)-2;"
              " d=mod(c,4);"
              " if d==0, b=linspace(lo,hi,n);"
              " elseif d==1, b=linspace(lo,hi);"
              " elseif d==2, b=linspace(hi,lo,n+3);"
              " else mm=linspace(lo,hi,1+mod(c,10)/10)+0;"
              " b=zeros(1,1); b(1)=mm; end"
            + fold("b")
            + " end"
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
        # A user function named linspace is the local
        # function, in both paths; an array named
        # linspace is indexing.
        self.check("r=linspace(3);\n"
                   "function y=linspace(x)\n"
                   " y=x+10;\nend\n", 13.0)
        self.check("linspace=[7 8]; r=linspace(2);", 8.0)
        # Inside a user function, on local scalars.
        self.check("r=f(3);\nfunction y=f(x)\n"
                   " b=linspace(0,x,4); y=b(3);\nend\n",
                   2.0)

    def test_fallbacks_stay_with_interpreter(self):
        # A nested linspace is not a data operand.
        self.check("r=sum(linspace(0,1,3));", 1.5,
                   path="interpreter")
        self.check("disp(linspace(0,1,3)); r=1;", 1.0,
                   path="interpreter")
        self.check("linspace(0,1,3); r=1;", 1.0,
                   path="interpreter")
        # Logical endpoints/count: the interpreter
        # takes true as 1; the real subset does not.
        self.check("b=linspace(true,2,3); r=b(2);", 1.5,
                   path="interpreter")
        self.check("b=linspace(1,2,true); r=numel(b);",
                   1.0, path="interpreter")
        # Complex endpoints stay with the interpreter.
        value, path = run_aot(
            "b=linspace(1+2i,3,3); r=real(b(2));", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value, 2.0)

    def test_errors_stand(self):
        # A wrong argument count, a non-finite count
        # (literal, computed and runtime alike), an
        # array or string endpoint/count and an
        # undefined operand are interpreter errors;
        # the compiled path must fall back and
        # reproduce them, never answer silently.
        for src in ("b=linspace(1); r=1;",
                    "b=linspace(1,2,3,4); r=1;",
                    "b=linspace(1,2,1/0); r=1;",
                    "b=linspace(1,2,0/0); r=1;",
                    "k=1/0; b=linspace(1,2,k); r=1;",
                    "k=0/0; b=linspace(1,2,k); r=1;",
                    "b=linspace(0,1,1e999); r=1;",
                    "r=linspace(0,9,1/0);",
                    "a=[1 2]; b=linspace(a,2,3); r=1;",
                    "a=[1 2]; b=linspace(1,2,a); r=1;",
                    "b=linspace(1,2,[3 4]); r=1;",
                    "b=linspace('a',2,3); r=1;",
                    "b=linspace(y,2,3); r=1;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source; exact
        # agreement first. Before step 295 this
        # source fell back, so the interpreter time
        # is the pre-change time.
        src = ("s=0; for k=1:2000,"
               " b=linspace(0,k,100);"
               " s=s+b(50)+b(100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-linspace295-") as td:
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
        print(f"linspace hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
