#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for pow2(x, e) in the AOT subset (step 411).

pow2 was absent from aot.py entirely (grep -w pow2:
0 hits; atan2/hypot/mod/rem/sign already compiled,
log2 present only in comments). The two-input form
pow2(x, e) = x .* 2.^fix(e) is exact binary scaling,
so it can join bit-exactly where a libm
transcendental could not be promised to: np.log2
and C log2 differ by 1 ulp on 207 of 200,010 random
positive doubles, so log2 stays out, and so does
the one-input form pow2(e) = 2.^e (np.power(2, e)) -- joined at step 455 with <=1 ulp catalogued.

The interpreter truncates e toward zero, clips it
to [-10000, 10000], answers the canonical NaN for a
NaN exponent whatever x is, and otherwise returns
np.ldexp(x, expo). C ldexp is the same exact
scaling -- verified bit-for-bit against np.ldexp
on 200,015 seeded cases including subnormal,
overflow, signed-zero, Inf and NaN inputs -- so
the compiled form needs no fallback case: finite,
zero of either sign, Inf and NaN x, fractional and
infinite e all agree. A NaN x keeps its sign in
both paths, as np.ldexp has it; the sign of a NaN
a compiled program manufactures itself (0/0) is a
pre-existing compiled-arithmetic matter, so NaN x
is checked with isnan here, not by bits.

The array form, a 1-by-1 array operand, a logical
operand stay with the interpreter (one-input form compiled since step 455); a complex operand (an interpreter
error), wrong arity and a second output error
identically in both paths.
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
class TestAotPow2_411(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=pow2(1.5,10);", 1536.0)
        self.check("r=pow2(1,0);", 1.0)
        self.check("r=pow2(-1.5,-3);", -0.1875)
        # e truncates toward zero, both signs.
        self.check("r=pow2(1,2.9);", 4.0)
        self.check("r=pow2(1,-2.9);", 0.25)
        self.check("r=pow2(3,0.999);", 3.0)
        # Saturation: e clips at +-10000, Inf e
        # included; zero x stays zero (sign kept),
        # nonzero x saturates to Inf or signed zero.
        self.check("r=pow2(0,1/0);", 0.0)
        self.check("r=pow2(-0,-1/0);", -0.0)
        self.check("r=pow2(1,1/0);", math.inf)
        self.check("r=pow2(-1,1/0);", -math.inf)
        self.check("r=pow2(-1,-1/0);", -0.0)
        self.check("r=pow2(1,10000.9);", math.inf)
        self.check("r=pow2(1,-10000.9);", 0.0)
        # NaN exponent: the canonical NaN, bit-exact,
        # whatever x is. NaN x: NaN in both paths.
        self.check("r=pow2(1,0/0);")
        self.check("r=pow2(0,0/0);")
        self.check("r=pow2(1/0,0/0);")
        self.assertEqual(bits(run_aot("r=pow2(1,0/0);",
                                      "r")[0]),
                         bits(math.nan))
        self.check("r=pow2(0/0,3);")
        self.check("r=pow2(-(0/0),3);")
        # Inf x scales to itself, sign kept.
        self.check("r=pow2(1/0,-100);", math.inf)
        self.check("r=pow2(-1/0,100);", -math.inf)
        # Subnormal boundary, exact gradual underflow:
        # 2^-1074 is the smallest subnormal, half of
        # it rounds to zero, 3*2^-1075 ties to 2^-1073.
        self.check("r=pow2(1,-1074);", 5e-324)
        self.check("r=pow2(1,-1075);", 0.0)
        self.check("r=pow2(3,-1075);", 2 * 5e-324)
        self.check("r=pow2(-3,-1075);", -2 * 5e-324)
        self.check("r=pow2(5e-324,-1);", 0.0)
        self.check("r=pow2(5e-324,1);", 2 * 5e-324)
        # Overflow boundary.
        self.check("r=pow2(1,1023);", 2.0 ** 1023)
        self.check("r=pow2(2,1023);", math.inf)
        self.check("r=pow2(1.7976931348623157e308,1);",
                   math.inf)
        self.check("r=pow2(-1.7976931348623157e308,1);",
                   -math.inf)
        # In expressions and user functions.
        self.check("x=1.5; r=pow2(x,4)+pow2(x,-4);", 24.09375)
        self.check("function y=f(x), y=pow2(x,3); end"
                   " r=f(2);", 16.0)

    def test_fallbacks_and_errors(self):
        # Array form, 1-by-1 array and logical operands
        # stay with the interpreter; one-input pow2(e)
        # compiled since step 455.
        self.check("r=pow2(3);", 8.0)
        self.check("r=pow2(0.5);", 2**0.5)
        self.check("a=[1 2]; b=[3 4]; c=pow2(a,b);"
                   " r=sum(c);", 40.0, path="interpreter")
        self.check("a=[1 2]; r=pow2(a,2);",
                   path="interpreter")
        self.check("a=[5]; r=pow2(a,2);", 20.0,
                   path="interpreter")
        self.check("r=pow2(true,2);", 4.0,
                   path="interpreter")
        self.check("r=pow2(2,true);", 4.0,
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning:
        # an array named pow2 indexes, a local
        # function wins.
        self.check("pow2=[10 20 30]; r=pow2(2);", 20.0)
        self.check("function y=pow2(x,e), y=x+e; end"
                   " r=pow2(5,6);", 11.0)
        # Complex operand, wrong arity, a second
        # output and a string operand error
        # identically in both paths.
        for src in ("r=pow2(1+2i,3);",
                    "r=pow2(1,3i);",
                    "r=pow2(1,2,3);",
                    "r=pow2();",
                    "[a,b]=pow2(1,2); r=a;",
                    "r=pow2('a',2);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-pow2-411-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(pow2(1.5,10)), disp(pow2(1,-2.9)),"
                " disp(pow2(1,0/0)), disp(pow2(1,1/0)),"
                " disp(pow2(-1,-1/0))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1536", "0.25", "NaN", "Inf", "0"])
            # One-input form compiled since step 455.
            build_standalone("disp(pow2(3))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.stdout.strip(), "8")

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded cases: x = m/2^20 with m in
        # [2^20, 2^21) (varied mantissa in [1, 2)),
        # e in [0, 60]. The hash folds pow2(x, e)
        # scaled by 2^40 modulo a prime, exact in
        # doubles, so any bit difference in the
        # scaled value moves the hash.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " e=mod(floor(s/1048576),61);"
               " y=pow2(x,e);"
               " h=mod(h*1000003"
               "+mod(y*1099511627776,2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_subnormal_batch_bitwise(self):
        # 10,000 seeded cases through the subnormal
        # boundary: x in [1, 2) either sign, e in
        # [-1054, -1000], so y spans the subnormal
        # range and the smallest normals; the hash
        # folds y scaled back by 2^1074 through
        # pow2 itself.
        src = ("s=123456789; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1054+mod(floor(s/1048576),55);"
               " y=pow2(x,e);"
               " h=mod(h*1000003"
               "+mod(pow2(y,1074),2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_fractional_e_batch_bitwise(self):
        # 10,000 seeded cases with fractional e of
        # either sign (truncation toward zero) and
        # negative x; with the batches above this is
        # 40,000 seeded cases.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=-(1048576+mod(s,1048576))/1048576;"
               " e=mod(floor(s/1048576),121)-60"
               "+(mod(s,7)-3)/10;"
               " y=pow2(x,e);"
               " h=mod(h*1000003"
               "+mod(y*1099511627776,2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:50000,"
               " s=s+pow2(mod(k,97)/16,mod(k,41)-20);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-pow2-411-") as td:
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
        print(f"pow2 hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
