#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for scalar lcm in the AOT subset (step 387).

Scalar lcm(x, y) was uncompiled: r=lcm(4,6) fell back
to the interpreter. It now compiles via _CALL2 ->
taraz_lcm, a C Euclid loop plus the exact product.
The interpreter requires finite integer inputs and
computes on exact Python integers (lcm(0, x) = 0,
lcm(0, 0) included, sign folded away); inputs up to
2^53 are exact in long long, but the lcm itself
reaches about 2^106, past a double's exact integers,
so (a/gcd)*b is formed exactly in unsigned __int128
and rounded once to double, ties to even -- the same
rounding as the interpreter's float of the exact
integer, hence bit-exact. Non-integer, NaN/Inf or
magnitude past 2^53 exits the binary with the
fallback code, so the interpreter's exact result
(past 2^53) or its exact error (the rest) stands.
The array form stays with the interpreter; lcm has
no multi-output form.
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
class TestAotLcm387(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=lcm(4,6);", 12.0)
        self.check("r=lcm(-4,6);", 12.0)
        self.check("r=lcm(4,-6);", 12.0)
        self.check("r=lcm(-4,-6);", 12.0)
        self.check("r=lcm(0,5);", 0.0)
        self.check("r=lcm(5,0);", 0.0)
        self.check("r=lcm(0,-5);", 0.0)
        self.check("r=lcm(0,0);", 0.0)
        self.check("r=1/lcm(0,5);", math.inf)
        self.check("r=lcm(21,6);", 42.0)
        self.check("r=lcm(17,5);", 85.0)
        self.check("x=21; y=6; r=lcm(x,y);", 42.0)
        self.check("r=lcm(4,6)+lcm(21,6);", 54.0)
        self.check("function y=f(x), y=lcm(x,6); end"
                   " r=f(4);", 12.0)
        # Boundary of the exact input range: 2^53 itself,
        # and a result far past 2^53 rounded once from the
        # exact integer (expected values are Python's
        # float of the exact lcm, computed independently).
        self.check("r=lcm(9007199254740992,1);",
                   9007199254740992.0)
        self.check("r=lcm(9007199254740992,"
                   "9007199254740992);",
                   9007199254740992.0)
        self.check("r=lcm(9007199254740992,"
                   "9007199254740991);",
                   float(81129638414606672688589750403072))
        self.check("r=lcm(9007199254740991,"
                   "9007199254740989);",
                   float(81129638414606645666991986180099))
        # Exact ties between two doubles, both parities:
        # a = 3*2^51, b odd, the exact lcm sits halfway
        # and must round to the even mantissa.
        self.check("r=lcm(6755399441055744,"
                   "3002399751580331);",
                   float(20282409603651672675747064971264))
        self.check("r=lcm(6755399441055744,"
                   "3002399751580333);",
                   float(20282409603651686186545947082752))

    def test_fallbacks_and_errors(self):
        # Past 2^53 the interpreter's exact-integer lcm
        # stands; the binary exits 42 and run_aot falls
        # back, it does not guess.
        self.check("r=lcm(18014398509481984,4);",
                   18014398509481984.0, path="interpreter")
        self.check("r=lcm(0,18014398509481984);", 0.0,
                   path="interpreter")
        # The array form stays with the interpreter.
        self.check("a=[4 6]; b=lcm(a,3);"
                   " r=b(1)*100+b(2);", 1206.0,
                   path="interpreter")
        self.check("a=[4 6]; b=lcm(3,a);"
                   " r=b(1)*100+b(2);", 1206.0,
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning: an
        # array named lcm indexes, a local function wins.
        self.check("lcm=[10 20 30]; r=lcm(2);", 20.0)
        self.check("function y=lcm(x,y), y=x+y+100; end"
                   " r=lcm(1,2);", 103.0)
        # Non-integer / non-finite inputs, wrong arity
        # and a second output error identically in both
        # paths (the compiled binary falls back, the
        # interpreter raises its own error).
        for src in ("r=lcm(1.5,3);",
                    "r=lcm(3,0.5);",
                    "r=lcm(1/0,3);",
                    "r=lcm(0/0,3);",
                    "r=lcm(12);",
                    "r=lcm(1,2,3);",
                    "[a,b]=lcm(4,6); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        # No interpreter to fall back to: a valid lcm
        # prints, lcm(0,5) prints 0, a non-integer one
        # reports and exits 1 instead of printing a
        # guessed value.
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-lcm387-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone("disp(lcm(4,6))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "12")
            build_standalone("disp(lcm(0,5))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "0")
            build_standalone("disp(lcm(1.5,3))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("lcm", run.stderr)

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded scalar cases in one program;
        # exact-integer hash of lcm results, signs and
        # zeros included via the centred residues.
        src = ("s=987654321; h=0;"
               " for k=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2000001)-1000000;"
               " s=mod(s*48271,2147483647);"
               " y=mod(s,2000001)-1000000;"
               " h=mod(h*1000003+lcm(x,y),2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_batch_large_bitwise(self):
        # 20,000 seeded cases with inputs spread up to
        # 2^53, so the exact lcm reaches about 2^106 and
        # the single ties-to-even rounding is exercised;
        # the hash takes the result mod a small prime
        # (fmod of an integer-valued double is exact).
        src = ("s=987654321; h=0;"
               " for k=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=s*4194304+mod(s,4194304);"
               " s=mod(s*48271,2147483647);"
               " y=s*4194304+mod(s,4194304);"
               " h=mod(h*1000003+mod(lcm(x,y),1000003),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; a=123456; b=789012;"
               " for k=1:20000,"
               " a=mod(a+12345,1000003);"
               " b=mod(b+67891,999983);"
               " s=s+lcm(a,b); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-lcm387-") as td:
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
        print(f"lcm hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
