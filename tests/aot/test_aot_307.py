#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for logspace in the AOT subset (step 307).

linspace compiled at step 295; logspace was the
grid-construction fallback left beside it. Now
b = logspace(lo, hi) / logspace(lo, hi, n) and
logspace(lo, hi, n) in a scalar context only when
floor(n) is 1 compile, on linspace's terms.

Semantics are the interpreter's, probed before
implementation: default n is 50, n == 1 is 10^hi
alone, n <= 0 the empty 1-by-0, a non-integer n
floors, and hi == pi is the documented special case
spanning 10^lo..pi with the last point pi bit for
bit (n == 1 there is pi). The exponent row is the
interpreter's np.linspace double formula replicated
exactly (step = (hi-lo)/(n-1), points i*step+lo,
last exponent forced); each point is libm
pow(10, x). NumPy's power and libm pow can differ
by 1 ulp -- measured 11074/40000 seeded exponents,
max 1 ulp, before implementation -- the standing
transcendental terms since step 16, so value checks
here allow 1 ulp while shapes, counts, the pi
endpoint, Inf and NaN propagation are exact.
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


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", a))[0]
    ib = struct.unpack(">q", struct.pack(">d", b))[0]
    # Monotone map for sign-magnitude doubles.
    ia = ia if ia >= 0 else -(2**63) - ia
    ib = ib if ib >= 0 else -(2**63) - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotLogspace307(unittest.TestCase):
    def check(self, src, expected=None, path="compiled",
              exact=False):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            if expected is not None \
                    and math.isnan(expected):
                self.assertEqual(
                    math.copysign(1.0, value),
                    math.copysign(1.0, expected), src)
            return
        if exact or math.isinf(interp):
            self.assertEqual(bits(value), bits(interp), src)
        else:
            self.assertLessEqual(ulp_diff(value, interp), 1,
                                 src)
        if expected is not None:
            if exact or math.isinf(expected):
                self.assertEqual(bits(value),
                                 bits(expected), src)
            else:
                self.assertLessEqual(
                    ulp_diff(value, expected), 1, src)

    def test_assignment_forms(self):
        self.check("b=logspace(0,2,5); r=b(1);", 1.0)
        self.check("b=logspace(0,2,5); r=b(3);", 10.0)
        self.check("b=logspace(0,2,5); r=b(5);", 100.0)
        self.check("b=logspace(0,2,5); r=b(2);",
                   3.1622776601683795)
        self.check("b=logspace(2,0,3); r=b(2);", 10.0)
        self.check("b=logspace(-1,1,3); r=b(1);", 0.1)
        # Default count is 50, one row.
        self.check("b=logspace(0,1);"
                   " r=size(b,1)*100+size(b,2);", 150.0,
                   exact=True)
        self.check("b=logspace(0,1); r=b(50);", 10.0)
        # Scalar-expression endpoints and count.
        self.check("x=1; b=logspace(x-1,x+1,2*x+3);"
                   " r=b(5);", 100.0)
        self.check("b=logspace(0,2,3);"
                   " r=size(b,1)*10+size(b,2);", 13.0,
                   exact=True)

    def test_pi_special_case(self):
        # hi == pi spans 10^lo..pi, last point pi
        # bit for bit; n == 1 is pi.
        self.check("b=logspace(0,pi,5); r=b(5);",
                   math.pi, exact=True)
        self.check("b=logspace(0,pi,5); r=b(1);", 1.0)
        self.check("b=logspace(0,pi,5); r=b(3);",
                   math.sqrt(math.pi))
        self.check("b=logspace(0,pi,1); r=b(1);",
                   math.pi, exact=True)
        self.check("b=logspace(0,pi); r=b(50);",
                   math.pi, exact=True)
        self.check("r=logspace(0,pi,1)+0;", math.pi,
                   exact=True)

    def test_count_forms(self):
        self.check("b=logspace(1,2,1); r=b(1);", 100.0)
        self.check("b=logspace(1,2,1.9); r=b(1);", 100.0)
        self.check("b=logspace(1,2,0);"
                   " r=size(b,1)*10+size(b,2);", 10.0,
                   exact=True)
        self.check("b=logspace(1,2,-3); r=numel(b);",
                   0.0, exact=True)
        self.check("b=logspace(0,2,2.7); r=numel(b);",
                   2.0, exact=True)
        self.check("k=4; b=logspace(0,3,k); r=b(4);",
                   1000.0)
        self.check("k=0; b=logspace(0,3,k); r=numel(b);",
                   0.0, exact=True)

    def test_scalar_context(self):
        # Only floor(n) == 1 is 1-by-1, and it is
        # 10^hi (pi in the pi case, pinned above).
        self.check("r=logspace(0,2,1)+1;", 101.0)
        self.check("r=logspace(0,2,1.9)+0;", 100.0)
        self.check("k=1.9; r=logspace(0,2,k)+1;", 101.0)
        self.check("x=7; r=logspace(x,2,1)+0;", 100.0)
        # A literal count other than 1.x, the default
        # count, and a runtime count that is not 1.x
        # stay with the interpreter (the row itself).
        self.check("r=logspace(0,2,5);", 1.0,
                   path="interpreter")
        self.check("r=logspace(0,2);", 1.0,
                   path="interpreter")
        self.check("k=5; r=logspace(0,2,k);", 1.0,
                   path="interpreter")

    def test_extreme_and_nonfinite(self):
        # Overflow/underflow of 10^x as the
        # interpreter has it; Inf/NaN endpoints
        # propagate through the exponent formula.
        # Interior overflow is Inf; a finite endpoint
        # at/above log10(DBL_MAX) is the interpreter's
        # OverflowError (pinned in test_errors_stand),
        # except the pi case, which never forces
        # 10**lo and keeps the Inf.
        self.check("b=logspace(300,308,3); r=b(2);",
                   1e304)
        self.check("b=logspace(320,pi,3); r=b(1);",
                   math.inf, exact=True)
        self.check("b=logspace(-320,-300,3); r=b(1);",
                   1e-320)
        self.check("b=logspace(1/0,pi,4); r=b(1);",
                   -math.nan)
        self.check("b=logspace(-1/0,pi,4); r=b(1);",
                   -math.nan)
        self.check("b=logspace(0,1/0,3); r=b(3);",
                   math.inf, exact=True)
        self.check("b=logspace(0,-1/0,3); r=b(3);",
                   0.0, exact=True)
        self.check("b=logspace(1/0,2,3); r=b(1);",
                   math.inf, exact=True)
        self.check("b=logspace(-1/0,2,3); r=b(1);",
                   0.0, exact=True)
        self.check("x=0*(1/0); b=logspace(x,1,3);"
                   " r=b(2);", math.nan)
        self.check("x=0*(1/0); b=logspace(0,x,3);"
                   " r=b(3);", math.nan)
        # -0 exponent endpoint: 10^-0 is 1.
        self.check("b=logspace(-0,1,3); r=b(1);", 1.0)

    def test_in_place_and_reassignment(self):
        # The arguments read the old target before it
        # is resized.
        self.check("b=[0 1 2];"
                   " b=logspace(b(1),b(3),numel(b));"
                   " r=b(2);", 10.0)
        self.check("b=logspace(0,2,5);"
                   " b=logspace(0,1,3); r=b(3);", 10.0)
        self.check("b=logspace(0,2,5);"
                   " b=logspace(0,2,0); r=numel(b);",
                   0.0, exact=True)

    def test_seeded_batch(self):
        # 3000 seeded cases in one compiled program,
        # linspace step 295's shape: runtime count
        # -2..12, the default 50, reversed endpoints,
        # scalar-context 1.x count; endpoints v*2^e
        # with Inf/-Inf, both NaN signs, -0, pi and
        # +/-300 injected. Shape folds exactly; each
        # element folds as round(log10(|x|)*1e6) so
        # the standing 1-ulp pow difference (relative
        # 2e-16) cannot move the hash, while a wrong
        # point, shape or count does. Equal hashes
        # and disp output against the interpreter.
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
                " else sg=(x<0); ex=0;"
                " code=round(log(abs(x))/log(10)"
                "*1000000)+400000000; end"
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
            " elseif t==5, %s=pi;"
            " elseif t==6, %s=300;"
            " elseif t==7, %s=-300; end")
        src = (
            "s=987654321; h1=0; h2=0;"
            " code=0; sg=0; ex=0; mant=0; x=0; mm=0;"
            " lo=0; hi=0; v=0; t=0; e=0; n=0;"
            " for c=1:3000"
            + (endpoint % (("lo",) * 9))
            + (endpoint % (("hi",) * 9))
            + " n=mod(c,15)-2;"
              " d=mod(c,4);"
              " if d==0, b=logspace(lo,hi,n);"
              " elseif d==1, b=logspace(lo,hi);"
              " elseif d==2, b=logspace(hi,lo,n+3);"
              " else mm=logspace(lo,hi,1+mod(c,10)/10)+0;"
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
        self.check("r=logspace(3);\n"
                   "function y=logspace(x)\n"
                   " y=x+10;\nend\n", 13.0, exact=True)
        self.check("logspace=[7 8]; r=logspace(2);",
                   8.0, exact=True)
        self.check("r=f(2);\nfunction y=f(x)\n"
                   " b=logspace(0,x,3); y=b(2);\nend\n",
                   10.0)

    def test_fallbacks_stay_with_interpreter(self):
        self.check("r=sum(logspace(0,1,3));",
                   1.0 + 10**0.5 + 10.0,
                   path="interpreter")
        self.check("disp(logspace(0,1,3)); r=1;", 1.0,
                   path="interpreter", exact=True)
        self.check("logspace(0,1,3); r=1;", 1.0,
                   path="interpreter", exact=True)
        self.check("b=logspace(true,2,3); r=b(2);",
                   10**1.5, path="interpreter")
        self.check("b=logspace(1,2,true); r=numel(b);",
                   1.0, path="interpreter", exact=True)
        value, path = run_aot(
            "b=logspace(1+2i,3,3); r=real(b(2));", "r")
        self.assertEqual(path, "interpreter")

    def test_errors_stand(self):
        for src in ("b=logspace(1); r=1;",
                    "b=logspace(1,2,3,4); r=1;",
                    "b=logspace(1,2,1/0); r=1;",
                    "b=logspace(1,2,0/0); r=1;",
                    "k=1/0; b=logspace(1,2,k); r=1;",
                    "k=0/0; b=logspace(1,2,k); r=1;",
                    "b=logspace(0,1,1e999); r=1;",
                    "r=logspace(0,2,1/0);",
                    "a=[1 2]; b=logspace(a,2,3); r=1;",
                    "a=[1 2]; b=logspace(1,2,a); r=1;",
                    "b=logspace(1,2,[3 4]); r=1;",
                    "b=logspace('a',2,3); r=1;",
                    "b=logspace(y,2,3); r=1;",
                    "b=logspace(0,320,3); r=1;",
                    "b=logspace(320,0,3); r=1;",
                    "b=logspace(0,320,1); r=1;",
                    "r=logspace(0,320,1)+0;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_hot_loop_timing(self):
        # Paired interleaved median timing,
        # interpreter vs binary, same source;
        # agreement within the 1-ulp pow terms first
        # (the sum can drift a few ulp). Before step
        # 307 this source fell back, so the
        # interpreter time is the pre-change time.
        src = ("s=0; for k=1:2000,"
               " b=logspace(0,k/100,100);"
               " s=s+b(50)+b(100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-logspace307-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                ulp_diff(float(out.stdout.strip()),
                         interp_value), 2000)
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
        print(f"logspace hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
