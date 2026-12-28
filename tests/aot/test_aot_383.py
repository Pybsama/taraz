#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for scalar gcd in the AOT subset (step 383).

Scalar gcd(x, y) was uncompiled: r=gcd(12,18) fell back
to the interpreter. It now compiles via _CALL2 ->
taraz_gcd, a C Euclid loop. The interpreter requires
finite integer inputs and computes on exact Python
integers (gcd(0,0) = 0, sign folded away); up to 2^53 a
double integer and its gcd are exact in long long and
in double, so the compiled result is bit-exact there.
Non-integer, NaN/Inf or magnitude past 2^53 exits the
binary with the fallback code, so the interpreter's
exact result (past 2^53) or its exact error (the rest)
stands. Array gcd and the [G,C,D] Bezout form stay with
the interpreter.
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
class TestAotGcd383(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=gcd(12,18);", 6.0)
        self.check("r=gcd(-12,18);", 6.0)
        self.check("r=gcd(12,-18);", 6.0)
        self.check("r=gcd(-12,-18);", 6.0)
        self.check("r=gcd(0,0);", 0.0)
        self.check("r=gcd(0,-5);", 5.0)
        self.check("r=gcd(-7,0);", 7.0)
        self.check("r=1/gcd(0,0);", math.inf)
        self.check("r=gcd(17,5);", 1.0)
        self.check("r=gcd(1071,462);", 21.0)
        self.check("x=1071; y=462; r=gcd(x,y);", 21.0)
        self.check("r=gcd(17,5)+gcd(100,10);", 11.0)
        # Boundary of the exact C range: 2^53 itself.
        self.check("r=gcd(9007199254740992,"
                   "4503599627370496);",
                   4503599627370496.0)
        self.check("r=gcd(9007199254740992,0);",
                   9007199254740992.0)
        self.check("function y=f(x), y=gcd(x,12); end"
                   " r=f(18);", 6.0)

    def test_fallbacks_and_errors(self):
        # Past 2^53 the interpreter's exact-integer gcd
        # stands; the binary exits 42 and run_aot falls
        # back, it does not guess.
        self.check("r=gcd(18014398509481984,4);", 4.0,
                   path="interpreter")
        self.check("r=gcd(0,18014398509481984);",
                   18014398509481984.0, path="interpreter")
        # Array and Bezout multi-output forms stay with
        # the interpreter.
        self.check("a=[12 18]; b=gcd(a,6);"
                   " r=b(1)*10+b(2);", 66.0,
                   path="interpreter")
        self.check("[g,c,d]=gcd(12,18);"
                   " r=g*100+c*10+d;", 591.0,
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning: an
        # array named gcd indexes, a local function wins.
        self.check("gcd=[10 20 30]; r=gcd(2);", 20.0)
        self.check("function y=gcd(x,y), y=x+y+100; end"
                   " r=gcd(1,2);", 103.0)
        # Non-integer / non-finite inputs and wrong
        # arity error identically in both paths (the
        # compiled binary falls back, the interpreter
        # raises its own error).
        for src in ("r=gcd(1.5,3);",
                    "r=gcd(3,0.5);",
                    "r=gcd(1/0,3);",
                    "r=gcd(0/0,3);",
                    "r=gcd(12);",
                    "r=gcd(1,2,3);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        # No interpreter to fall back to: a valid gcd
        # prints, a non-integer one reports and exits 1
        # instead of printing a guessed value.
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gcd383-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone("disp(gcd(12,18))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "6")
            build_standalone("disp(gcd(1.5,3))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("gcd", run.stderr)

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded scalar cases in one program;
        # exact-integer hash of gcd results, signs and
        # zeros included via the centred residues.
        src = ("s=987654321; h=0;"
               " for k=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=mod(s,2000001)-1000000;"
               " s=mod(s*48271,2147483647);"
               " y=mod(s,2000001)-1000000;"
               " h=mod(h*1000003+gcd(x,y),2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; a=123456; b=789012;"
               " for k=1:20000,"
               " a=mod(a+12345,1000003);"
               " b=mod(b+67891,999983);"
               " s=s+gcd(a,b); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gcd383-") as td:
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
        print(f"gcd hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
