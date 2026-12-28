#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for scalar nchoosek in the AOT subset (step 395).

sign, mod and rem already compiled; scalar nchoosek was
the first uncompiled candidate: r=nchoosek(5,2) fell back
to the interpreter. It now compiles via _CALL2 ->
taraz_nchoosek. The interpreter requires integers
0 <= k <= n (nchoosek(-0,-0) is 1) and returns float of
the exact binomial coefficient, Inf when that rounding
overflows. A plain double product v=v*(d+j)/j first
diverges from that at comb(55,26), so the C helper forms
the coefficient exactly in 32-bit limbs -- m = min(k,
n-k) factors (n-m+j)/j, each partial product the exact
comb(n-m+j, j), the factor formed in limbs so a huge n
loses nothing to a rounded n-m -- and rounds once at
the end, ties to even. The loop runs at most 1024 steps
however large n and k are (past that the coefficient is
at least 2^1024), and a partial product reaching the
overflow threshold 2^1024 - 2^970 makes the result Inf.
Negative, non-integer, k > n or non-finite inputs (NaN
and Inf included: the interpreter errors on both) exit
the binary with the fallback code, so the interpreter's
exact error stands; the vector combinations form, a
1-by-1 array operand and a logical operand stay with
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
class TestAotNchoosek395(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=nchoosek(5,2);", 10.0)
        self.check("r=nchoosek(0,0);", 1.0)
        self.check("r=nchoosek(-0,-0);", 1.0)
        self.check("r=nchoosek(5,-0);", 1.0)
        self.check("r=nchoosek(5,5);", 1.0)
        self.check("r=nchoosek(100,2);", 4950.0)
        self.check("r=nchoosek(100,98);", 4950.0)
        self.check("r=nchoosek(100,50);",
                   float(math.comb(100, 50)))
        # comb(55,26) is where a plain double product
        # first diverges from the correctly rounded exact
        # coefficient.
        self.check("r=nchoosek(55,26);",
                   float(math.comb(55, 26)))
        self.check("x=10; r=nchoosek(x,3);", 120.0)
        self.check("r=nchoosek(5,2)+nchoosek(6,3);", 30.0)
        self.check("function y=f(x), y=nchoosek(x,2); end"
                   " r=f(9);", 36.0)
        # m = 1 at both ends, however large n is.
        self.check("r=nchoosek(123456789,1);", 123456789.0)
        self.check("r=nchoosek(123456789,123456788);",
                   123456789.0)
        self.check("r=nchoosek(1e300,0);", 1.0)
        self.check("r=nchoosek(1e300,1);", 1e300)
        self.check("r=nchoosek(1e300,1e300);", 1.0)
        self.check("r=nchoosek(1.7976931348623157e308,1);",
                   1.7976931348623157e308)
        # Huge n with a small m: the exact factor n-m+j
        # is formed in limbs, never as a rounded double
        # subtraction; past the overflow threshold the
        # result is Inf, as float of the exact integer.
        self.check("r=nchoosek(1e150,2);",
                   float(math.comb(int(1e150), 2)))
        self.check("r=nchoosek(1e100,3);",
                   float(math.comb(int(1e100), 3)))
        self.check("r=nchoosek(1.896e154,2);",
                   float(math.comb(int(1.896e154), 2)))
        self.check("r=nchoosek(1.897e154,2);", math.inf)
        self.check("r=nchoosek(1e300,2);", math.inf)
        self.check("r=1/nchoosek(1e300,2);", 0.0)
        # Past 2^53 the inputs are still exact integers
        # and the coefficient is still exact in limbs.
        self.check("r=nchoosek(9007199254740992,2);",
                   float(math.comb(2 ** 53, 2)))
        self.check("r=nchoosek(9007199254740994,2);",
                   float(math.comb(2 ** 53 + 2, 2)))
        # The finite/Inf boundary at the centre:
        # comb(1028,514) is finite, comb(1030,515) is not.
        self.check("r=nchoosek(1028,514);",
                   float(math.comb(1028, 514)))
        self.check("r=nchoosek(1030,515);", math.inf)
        self.check("r=nchoosek(2048,1024);", math.inf)

    def test_fallbacks_and_errors(self):
        # The vector combinations form, a 1-by-1 array
        # operand and a logical operand stay with the
        # interpreter.
        self.check("a=[1 2 3]; b=nchoosek(a,2);"
                   " r=b(2,1)*10+b(3,2);", 13.0,
                   path="interpreter")
        self.check("a=[5]; r=nchoosek(a,2);", 10.0,
                   path="interpreter")
        self.check("k=[2]; r=nchoosek(5,k);", 10.0,
                   path="interpreter")
        self.check("r=nchoosek(true,1);", 1.0,
                   path="interpreter")
        self.check("r=nchoosek(5,true);", 5.0,
                   path="interpreter")
        # Shadowing keeps the interpreter's meaning: an
        # array named nchoosek indexes, a local function
        # wins.
        self.check("nchoosek=[10 20 30]; r=nchoosek(2);",
                   20.0)
        self.check("function y=nchoosek(x,k), y=x+k; end"
                   " r=nchoosek(5,2);", 7.0)
        # Negative, non-integer, k > n and non-finite
        # inputs, wrong arity and a second output error
        # identically in both paths (the compiled binary
        # falls back, the interpreter raises its own
        # error).
        for src in ("r=nchoosek(-1,0);",
                    "r=nchoosek(5,-1);",
                    "r=nchoosek(5,6);",
                    "r=nchoosek(5.5,2);",
                    "r=nchoosek(5,2.5);",
                    "r=nchoosek(0/0,0);",
                    "r=nchoosek(5,0/0);",
                    "r=nchoosek(1/0,0);",
                    "r=nchoosek(5,1/0);",
                    "r=nchoosek(5+0i,2);",
                    "r=nchoosek(5);",
                    "r=nchoosek(5,2,1);",
                    "[a,b]=nchoosek(5,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_exhaustive_small_domain_standalone(self):
        # Every (n, k) with n <= 60 in one standalone
        # run: disp of an integral double is its exact
        # integer digits, so the 1891 lines identify
        # every result bit for bit. Expected lines are
        # Python's float of the exact coefficient,
        # computed independently of both paths.
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-nck395-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "for n=0:60, for k=0:n,"
                " disp(nchoosek(n,k)), end, end", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(len(lines), 1891)
            pos = 0
            for n in range(61):
                for k in range(n + 1):
                    self.assertEqual(
                        lines[pos].strip(),
                        "%.0f" % float(math.comb(n, k)),
                        f"nchoosek({n},{k})")
                    pos += 1
            # No interpreter to fall back to: an invalid
            # input reports and exits 1 instead of
            # printing a guessed value.
            build_standalone("disp(nchoosek(5,6))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("nchoosek", run.stderr)
            build_standalone("disp(nchoosek(5,2))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "10")

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded scalar cases, n in 0..300 and
        # k in 0..n, in one program; the hash takes each
        # result mod a small prime (fmod of an
        # integer-valued double is exact).
        src = ("s=987654321; h=0;"
               " for t=1:20000,"
               " s=mod(s*48271,2147483647);"
               " n=mod(s,301);"
               " s=mod(s*48271,2147483647);"
               " k=mod(s,n+1);"
               " h=mod(h*1000003"
               "+mod(nchoosek(n,k),1000003),2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_large_batch_bitwise(self):
        # 10,000 seeded cases with n spread up to about
        # 2^53 and m = min(k, n-k) in 2..5 at either end,
        # so the exact coefficient reaches about 2^265
        # and the single ties-to-even rounding is
        # exercised; then 10,000 seeded huge-n cases,
        # n up to about 1e151 with k=2, through the
        # exact limb factor.
        src = ("s=987654321; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " n=s*4194304+mod(s,4194304)+10;"
               " s=mod(s*48271,2147483647);"
               " m=2+mod(s,4);"
               " k=m; if mod(s,2)==0, k=n-m; end"
               " h=mod(h*1000003"
               "+mod(nchoosek(n,k),1000003),2147483647);"
               " end r=h;")
        self.check(src)
        src = ("s=123456789; h=0;"
               " for t=1:10000,"
               " s=mod(s*48271,2147483647);"
               " n=(mod(s,1000000)+1)*1e145;"
               " h=mod(h*1000003"
               "+mod(nchoosek(n,2),1000003),2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:5000,"
               " s=s+mod(nchoosek(100+mod(k*37,101),50),"
               "1000003);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-nck395-") as td:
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
        print(f"nchoosek hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
