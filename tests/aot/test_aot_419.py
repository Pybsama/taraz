#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sind / cosd in the AOT subset (step 419).

Both were absent from aot.py entirely. The interpreter
reduces exactly modulo 360 (np.mod), answers the exact
table at the multiples of 30 and 45 degrees (sqrt(2)/2
and sqrt(3)/2 at 45/60 and kin, sind(30) = 1/2,
cosd(90) = +0), and otherwise takes sin/cos of the
reduced angle times the once-rounded pi/180. The
compiled form mirrors each step -- taraz_mod (fmod is
exact at every magnitude, and its sign adjustment is
np.mod's single addition, so a tiny negative angle
reduces to exactly 360.0 in both), the same table with
the two roots as exact hex doubles, the step-415
constant 0x1.1df46a2529d39p-6, and libm sin/cos as the
compiled sin/cos already use -- so it is bit-exact on
the whole domain: signed zero (sind(-0) and sind(-180)
are +0 through the table), subnormal, huge arguments,
Inf (reduces to NaN) and NaN included, no fallback
case. Scalar and elementwise-array forms compile (the
_CALL1 route); a logical or complex operand stays with
the interpreter, and wrong arity / a string operand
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

SQ2 = math.sqrt(2.0) / 2.0
SQ3 = math.sqrt(3.0) / 2.0


def bits(x):
    return struct.pack(">d", float(x)).hex()


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotSinCosDeg_419(unittest.TestCase):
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

    def test_scalar_exact_table(self):
        # Every row of both exact tables.
        for ang, sv, cv in (
                (0, 0.0, 1.0), (30, 0.5, SQ3), (45, SQ2, SQ2),
                (60, SQ3, 0.5), (90, 1.0, 0.0),
                (120, SQ3, -0.5), (135, SQ2, -SQ2),
                (150, 0.5, -SQ3), (180, 0.0, -1.0),
                (210, -0.5, -SQ3), (225, -SQ2, -SQ2),
                (240, -SQ3, -0.5), (270, -1.0, 0.0),
                (300, -SQ3, 0.5), (315, -SQ2, SQ2),
                (330, -0.5, SQ3)):
            self.check(f"r=sind({ang});", sv)
            self.check(f"r=cosd({ang});", cv)
        # Negative and whole-turn equivalents reduce
        # exactly, signed zeros included.
        self.check("r=sind(-0);", 0.0)
        self.check("r=cosd(-0);", 1.0)
        self.check("r=sind(-180);", 0.0)
        self.check("r=sind(-30);", -0.5)
        self.check("r=cosd(-90);", 0.0)
        self.check("r=cosd(-270);", 0.0)
        self.check("r=sind(360);", 0.0)
        self.check("r=sind(-360);", 0.0)
        self.check("r=cosd(720);", 1.0)
        self.check("r=sind(360000030);", 0.5)
        self.check("r=cosd(-360000060);", 0.5)
        self.check("r=sind(9007199254740992);")
        self.check("r=cosd(-1152921504606846976);")

    def test_scalar_general_and_edges(self):
        self.check("r=sind(33.3);")
        self.check("r=cosd(77.7);")
        self.check("r=sind(-12345.678);")
        self.check("r=cosd(12345.678);")
        # Just off a special angle is not the table.
        self.check("r=sind(30.000000000000004);")
        self.check("r=cosd(89.99999999999999);")
        self.check("r=sind(180.00000000000003);")
        # Huge finite arguments reduce exactly.
        self.check("r=sind(1e308);")
        self.check("r=cosd(-1e308);")
        self.check("r=sind(1.7976931348623157e308);")
        self.check("r=cosd(-1.7976931348623157e308);")
        # Inf reduces to NaN; NaN stays NaN.
        self.check("r=sind(1/0);")
        self.check("r=sind(-1/0);")
        self.check("r=cosd(1/0);")
        self.check("r=sind(0/0);")
        self.check("r=cosd(-(0/0));")
        # Subnormal boundary: a positive smallest
        # subnormal underflows to +0; a negative one
        # reduces to exactly 360 and answers
        # sin(2*pi) of the rounded constant, not -0.
        self.check("r=sind(5e-324);", 0.0)
        self.check("r=sind(-5e-324);",
                   -2.4492935982947064e-16)
        self.check("r=cosd(5e-324);", 1.0)
        self.check("r=cosd(-5e-324);", 1.0)
        self.check("r=sind(1e-300);")
        self.check("r=sind(-1e-300);")
        # In expressions and user functions.
        # 0.5^2 + (sqrt(3)/2)^2 is one ulp below 1 in
        # both paths, not 1.
        self.check("x=30; r=sind(x)^2+cosd(x)^2;",
                   0.9999999999999999)
        self.check("function y=f(x), y=sind(x)+cosd(x); end"
                   " r=f(45);", 2 * SQ2)

    def test_array_forms(self):
        self.check("a=[0 30;90 180]; b=sind(a);"
                   " r=sum(sum(b));", 1.5)
        self.check("a=[0 60;90 180]; b=cosd(a);"
                   " r=sum(sum(b));", 0.5)
        # In place.
        self.check("a=[30 90]; a=sind(a); r=a(1);", 0.5)
        self.check("a=[60 90]; a=cosd(a); r=a(2);", 0.0)

    def test_fallbacks_and_errors(self):
        # Logical and complex operands stay with the
        # interpreter.
        self.check("r=sind(true);", path="interpreter")
        self.check("r=cosd(true);", path="interpreter")
        value, path = run_aot("r=sind(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        value, path = run_aot("r=cosd(1+2i);", "r")
        self.assertEqual(path, "interpreter")
        # Shadowing keeps the interpreter's meaning.
        self.check("sind=[10 20 30]; r=sind(2);", 20.0)
        self.check("function y=cosd(x), y=x+1; end"
                   " r=cosd(5);", 6.0)
        # Wrong arity and a string operand error
        # identically in both paths.
        for src in ("r=sind(1,2);",
                    "r=sind();",
                    "r=cosd(1,2);",
                    "[a,b]=sind(1); r=a;",
                    "r=sind('a');",
                    "r=cosd('a');"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sincosd-419-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(sind(30)), disp(cosd(90)),"
                " disp(sind(1/0)), disp(cosd(180))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(lines,
                             ["0.5", "0", "NaN", "-1"])

    # The seeded batches fold floor(y * 2^53) modulo a
    # prime: y in [-1, 1] scaled by a power of two is
    # exact, the fold arithmetic is exact integer work
    # in doubles, and any bit difference in y at or
    # above 2^-53 moves the hash. 20,000 + 10,000 +
    # 10,000 iterations, sind and cosd each: 80,000
    # cases.
    _FOLD = (" h=mod(h*1000003"
             "+mod(floor(y*9007199254740992)+1073741823,"
             "2147483647),2147483647);"
             " h=mod(h*1000003"
             "+mod(floor(z*9007199254740992)+1073741823,"
             "2147483647),2147483647);")

    def test_seeded_degrees_batch_bitwise(self):
        # x in [-1024, 1024) degrees in steps of 1/1024,
        # with exact special angles forced regularly.
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2097152)/1024-1024;"
               " if mod(t,97)==0,"
               " x=mod(s,25)*30-360; end"
               " if mod(t,89)==0, x=x+45; end"
               " y=sind(x); z=cosd(x);"
               + self._FOLD +
               " end r=h;")
        self.check(src)

    def test_seeded_huge_batch_bitwise(self):
        # Huge arguments: up to about 2^71, every third
        # about 2^171, every fifth a whole number of
        # turns plus a fraction, either sign -- the
        # exact modulo-360 reduction is what is on
        # trial here.
        src = ("s=123456789; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2147483647)-1073741823)"
               "*1099511627776;"
               " if mod(t,3)==0,"
               " x=x*1.2676506002282294e30; end"
               " if mod(t,5)==0,"
               " x=mod(s,1000000007)*360"
               "+mod(s,36000)/100; end"
               " if mod(t,7)==0, x=-x; end"
               " y=sind(x); z=cosd(x);"
               + self._FOLD +
               " end r=h;")
        self.check(src)

    def test_seeded_tiny_batch_bitwise(self):
        # Tiny and subnormal arguments, either sign:
        # sind scaled back by 2^1074 (exact, and the
        # fold takes it modulo the prime with no added
        # offset to round the low bits away), cosd by
        # the usual fold.
        src = ("s=555555557; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " x=(1048576+mod(s,1048576))/1048576;"
               " if mod(s,2)==0, x=-x; end"
               " e=-1070+mod(t,4)*300;"
               " y=sind(pow2(x,e)); z=cosd(pow2(x,e));"
               " h=mod(h*1000003"
               "+mod(floor(pow2(y,1074)),2147483647),"
               "2147483647);"
               " h=mod(h*1000003"
               "+mod(floor(z*9007199254740992)+1073741823,"
               "2147483647),2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:50000,"
               " s=s+sind(mod(k,360))+cosd(mod(k,359));"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sincosd-419-") as td:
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
        print(f"sind/cosd hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
