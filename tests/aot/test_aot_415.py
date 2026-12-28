#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for deg2rad / rad2deg in the AOT subset (step 415).

Both were absent from aot.py entirely. The interpreter
is one multiplication by a once-rounded constant --
deg2rad: z * (pi / 180), rad2deg: z * (180 / pi) --
so embedding that exact double as a hex literal
(0x1.1df46a2529d39p-6 resp. 0x1.ca5dc1a63c1f8p+5)
and multiplying once in IEEE arithmetic is bit-exact
on the whole domain: signed zero, subnormal, Inf and
NaN included, no fallback case. Scalar and
elementwise-array forms compile (the _CALL1 route);
a logical or complex operand stays with the
interpreter, and wrong arity / a string operand
error identically in both paths.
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
class TestAotDegRad_415(unittest.TestCase):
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
        self.check("r=deg2rad(180);", math.pi)
        self.check("r=deg2rad(90);", math.pi / 2)
        self.check("r=deg2rad(0);", 0.0)
        self.check("r=deg2rad(-0);", -0.0)
        self.check("r=deg2rad(-45);", -math.pi / 4)
        self.check("r=rad2deg(pi);", 180.0)
        self.check("r=rad2deg(0);", 0.0)
        self.check("r=rad2deg(-0);", -0.0)
        # Inf keeps its sign; NaN stays NaN.
        self.check("r=deg2rad(1/0);", math.inf)
        self.check("r=rad2deg(-1/0);", -math.inf)
        self.check("r=deg2rad(0/0);")
        self.check("r=rad2deg(-(0/0));")
        # Overflow: rad2deg of the largest double is
        # Inf; deg2rad of it is finite and exact.
        self.check("r=rad2deg(1.7976931348623157e308);",
                   math.inf)
        self.check("r=deg2rad(1.7976931348623157e308);")
        # Subnormal boundary: the smallest subnormal
        # scaled down underflows to signed zero, scaled
        # up by rad2deg stays subnormal and exact.
        self.check("r=deg2rad(5e-324);", 0.0)
        self.check("r=deg2rad(-5e-324);", -0.0)
        self.check("r=rad2deg(5e-324);", 57 * 5e-324
                   if 57 * 5e-324 == float(5e-324 * (180 / math.pi))
                   else None)
        # Round trip is the interpreter's, bit for bit
        # (not identity in general).
        self.check("r=rad2deg(deg2rad(123.456));")
        self.check("r=deg2rad(rad2deg(1.234));")
        # In expressions and user functions.
        self.check("x=30; r=sin(deg2rad(x))+cos(deg2rad(x));")
        self.check("function y=f(x), y=rad2deg(x); end"
                   " r=f(1);")

    def test_array_forms(self):
        self.check("a=[0 90;180 270]; b=deg2rad(a);"
                   " r=sum(sum(b));", 3 * math.pi)
        self.check("a=[0 pi/2;pi 3*pi/2]; b=rad2deg(a);"
                   " r=sum(sum(b));", 540.0)
        # In place.
        self.check("a=[180 360]; a=deg2rad(a); r=a(2);",
                   2 * math.pi)

    def test_fallbacks_and_errors(self):
        # Logical and complex operands stay with the
        # interpreter.
        self.check("r=deg2rad(true);", path="interpreter")
        self.check("r=rad2deg(true);", path="interpreter")
        value, path = run_aot("r=deg2rad(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        # Shadowing keeps the interpreter's meaning.
        self.check("deg2rad=[10 20 30]; r=deg2rad(2);", 20.0)
        self.check("function y=deg2rad(x), y=x+1; end"
                   " r=deg2rad(5);", 6.0)
        # Wrong arity and a string operand error
        # identically in both paths.
        for src in ("r=deg2rad(1,2);",
                    "r=deg2rad();",
                    "r=rad2deg(1,2);",
                    "[a,b]=deg2rad(1); r=a;",
                    "r=deg2rad('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-degrad-415-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(deg2rad(180)), disp(rad2deg(pi)),"
                " disp(deg2rad(0/0)), disp(rad2deg(1/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(lines,
                             ["3.14159", "180", "NaN", "Inf"])

    def test_seeded_deg2rad_batch_bitwise(self):
        # 20,000 seeded cases: x = m/1024 degrees with
        # m in [0, 2^21), either sign; the hash folds
        # deg2rad(x) scaled by 2^44 modulo a prime,
        # exact in doubles, so any bit difference in
        # the scaled value moves the hash.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/1024;"
               " if mod(floor(s/2097152),2)==0, x=-x; end"
               " y=deg2rad(x);"
               " h=mod(h*1000003"
               "+mod(y*17592186044416,2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_rad2deg_batch_bitwise(self):
        # 10,000 seeded cases: x in [1, 2) radians,
        # either sign; hash folds rad2deg(x) * 2^42.
        src = ("s=123456789; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " y=rad2deg(x);"
               " h=mod(h*1000003"
               "+mod(y*4398046511104,2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_subnormal_batch_bitwise(self):
        # 10,000 seeded cases through the subnormal
        # boundary: x in [1, 2) scaled to about
        # 2^-1070, deg2rad shrinks it further into
        # the subnormal range and signed zero; the
        # hash folds y scaled back by 2^1074.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " y=deg2rad(pow2(x,-1070));"
               " h=mod(h*1000003"
               "+mod(pow2(y,1074),2147483647),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:50000,"
               " s=s+deg2rad(mod(k,360))+rad2deg(mod(k,7)/3);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-degrad-415-") as td:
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
        print(f"deg2rad/rad2deg hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
