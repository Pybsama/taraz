#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for nextpow2 in the AOT subset (step 399).

sign, mod and rem already compiled; isprime/primes
return logical/array shapes the double subset does not
carry, and log2/nthroot/realpow/pow2 go through libm
pow/log forms whose last bit need not match the
interpreter's numpy. nextpow2 is exact by construction:
the interpreter takes abs, then frexp, answering e-1
when the mantissa is exactly 0.5 and e otherwise, +0
at zero of either sign, +Inf at Inf of either sign and
the canonical NaN at NaN. C frexp is exact for every
finite double, subnormals included, and the result is
an integer in [-1074, 1024], exact in a double, so
taraz_nextpow2 (via _CALL1, scalar and elementwise
array assignment like factorial) is bit-exact on the
whole domain with no fallback case. A complex operand
(the interpreter takes its magnitude), a 1-by-1 array
operand and a logical operand stay with the
interpreter.
"""
import math
import os
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from aot import build_standalone, compile_binary, run_aot  # noqa: E402
from mr import run_source  # noqa: E402

CC = shutil.which("cc") or shutil.which("gcc") \
    or shutil.which("clang")


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotNextpow2_399(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=nextpow2(5);", 3.0)
        self.check("r=nextpow2(1000);", 10.0)
        self.check("r=nextpow2(1024);", 10.0)
        self.check("r=nextpow2(1025);", 11.0)
        self.check("r=nextpow2(1);", 0.0)
        self.check("r=nextpow2(2);", 1.0)
        self.check("r=nextpow2(3);", 2.0)
        self.check("r=nextpow2(4);", 2.0)
        self.check("r=nextpow2(0.5);", -1.0)
        self.check("r=nextpow2(0.75);", 0.0)
        self.check("r=nextpow2(1.5);", 1.0)
        self.check("r=nextpow2(-1);", 0.0)
        self.check("r=nextpow2(-8);", 3.0)
        self.check("r=nextpow2(-1000);", 10.0)
        # Just either side of a power of two.
        self.check("r=nextpow2(0.9999999999999999);", 0.0)
        self.check("r=nextpow2(1.0000000000000002);", 1.0)
        self.check("r=nextpow2(0.5000000000000001);", 0.0)
        # Zero of either sign gives +0 (1/+0 is +Inf).
        self.check("r=nextpow2(0);", 0.0)
        self.check("r=1/nextpow2(-0);", math.inf)
        # Inf of either sign gives +Inf; NaN the
        # canonical NaN (bit-compared in check()).
        self.check("r=nextpow2(1/0);", math.inf)
        self.check("r=nextpow2(-1/0);", math.inf)
        self.check("r=nextpow2(0/0);")
        # Domain ends: smallest subnormal, realmin,
        # eps, largest finite.
        self.check("r=nextpow2(5e-324);", -1074.0)
        self.check("r=nextpow2(-5e-324);", -1074.0)
        self.check("r=nextpow2(2.2250738585072014e-308);",
                   -1022.0)
        self.check("r=nextpow2(2.220446049250313e-16);",
                   -52.0)
        self.check("r=nextpow2(1.7976931348623157e308);",
                   1024.0)
        self.check("x=1000; r=nextpow2(x);", 10.0)
        self.check("r=nextpow2(5)+nextpow2(0.5);", 2.0)
        self.check("r=nextpow2(nextpow2(1000));", 4.0)
        self.check("function y=f(x), y=nextpow2(x); end"
                   " r=f(1000);", 10.0)

    def test_array_forms(self):
        # Elementwise assignment, shape preserved.
        self.check("a=[0.5 1 1.5; -8 0 1025];"
                   " b=nextpow2(a);"
                   " r=b(1,1)+b(1,3)*10+b(2,1)*100"
                   "+b(2,3)*1000;", 11309.0)
        self.check("a=[1 5; 0 8]; b=nextpow2(a);"
                   " r=b(1,2)*10+b(2,2);", 33.0)
        self.check("a=zeros(0,3); b=nextpow2(a);"
                   " r=numel(b);", 0.0)
        # In place, and Inf/NaN elements.
        self.check("a=[5 1/0 0/0 -0]; a=nextpow2(a);"
                   " r=a(1);", 3.0)
        self.check("a=[5 1/0]; b=nextpow2(a); r=b(2);",
                   math.inf)

    def test_exponent_sweep(self):
        # Every exact power of two in the double range,
        # 2^-1074 .. 2^1023, and 1.5 times each from
        # 2^-1073 up (below that x/2 underflows to 0):
        # the count of disagreements with the closed
        # form must be zero in both paths.
        self.check("bad=0; for e=-1074:1023,"
                   " if nextpow2(2^e)~=e, bad=bad+1; end,"
                   " end r=bad;", 0.0)
        self.check("bad=0; for e=-1073:1023,"
                   " x=2^e;"
                   " if nextpow2(x+x/2)~=e+1, bad=bad+1;"
                   " end, end r=bad;", 0.0)

    def test_fallbacks_and_errors(self):
        # Complex (magnitude), 1-by-1 array and logical
        # operands stay with the interpreter.
        self.check("r=nextpow2(3+4i);", 3.0,
                   path="interpreter")
        self.check("a=[5]; r=nextpow2(a);", 3.0,
                   path="interpreter")
        self.check("r=nextpow2([5]);", 3.0,
                   path="interpreter")
        self.check("r=nextpow2(true);", 0.0,
                   path="interpreter")
        self.check("r=nextpow2(false);", 0.0,
                   path="interpreter")
        self.check("a=[]; b=nextpow2(a); r=numel(b);",
                   0.0, path="interpreter")
        # Shadowing keeps the interpreter's meaning: an
        # array named nextpow2 indexes, a local
        # function wins.
        self.check("nextpow2=[10 20 30]; r=nextpow2(2);",
                   20.0)
        self.check("function y=nextpow2(x), y=x+1; end"
                   " r=nextpow2(5);", 6.0)
        # Wrong arity, a second output and a string
        # operand error identically in both paths.
        for src in ("r=nextpow2();",
                    "r=nextpow2(1,2);",
                    "[a,b]=nextpow2(5); r=a;",
                    "r=nextpow2('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-np2-399-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(nextpow2(1000)), disp(nextpow2(0)),"
                " disp(nextpow2(-8)),"
                " disp(nextpow2(5e-324)),"
                " disp(nextpow2(1/0))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["10", "0", "3", "-1074", "Inf"])

    def test_seeded_scalar_batch_bitwise(self):
        # 20,000 seeded fractional cases either side of
        # zero; the hash folds each result (shifted
        # positive) mod a prime, exact in doubles.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2000001)-1000000)/997;"
               " h=mod(h*1000003+nextpow2(x)+2000,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_scaled_batch_bitwise(self):
        # 20,000 seeded cases with a 31-bit mantissa
        # scaled by exact powers of 2^53 (multiplication
        # and division by 2^53 are exact, no overflow
        # or underflow in this range), exponents from
        # about 2^-1007 to 2^985, either sign.
        src = ("s=123456789; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2147483647)+1;"
               " s=mod(s*48271,2147483647);"
               " q=mod(s,38)-19;"
               " if q>0,"
               " for j=1:q, x=x*9007199254740992; end"
               " elseif q<0,"
               " for j=1:-q, x=x/9007199254740992; end"
               " end"
               " if mod(s,2)==0, x=-x; end"
               " h=mod(h*1000003+nextpow2(x)+2000,"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_array_batch_bitwise(self):
        # 10,000 seeded elements through the elementwise
        # assignment form, hashed in position order.
        src = ("s=555555557; a=zeros(1,10000);"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " a(t)=(mod(s,2000001)-1000000)/997;"
               " end"
               " b=nextpow2(a); h=0;"
               " for t=1:10000,"
               " h=mod(h*1000003+b(t)+2000,2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:20000,"
               " s=s+nextpow2(mod(k*37,100003)+0.5);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-np2-399-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True, text=True)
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
        print(f"nextpow2 hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
