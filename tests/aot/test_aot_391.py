#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for factorial in the AOT subset (step 391).

factorial was uncompiled: r=factorial(5) fell back to the
interpreter. It now compiles via _CALL1 -> taraz_factorial,
scalar and elementwise-array forms alike. The interpreter
requires a non-negative integer (factorial(-0) is 1),
returns Inf past 170, and otherwise float of the exact
integer factorial -- one ties-to-even rounding. A plain
double product rounds at every step and first diverges
from that at 28! (109 of the 171 finite values differ), so
the C helper forms the factorial exactly in 32-bit limbs
(170! is 1020 bits) and rounds once at the end, which is
bit-exact for every n in 0..170. Negative, non-integer or
non-finite inputs (NaN and Inf included: the interpreter
errors on both) exit the binary with the fallback code, so
the interpreter's exact error stands.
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
class TestAotFactorial391(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=factorial(0);", 1.0)
        self.check("r=factorial(-0);", 1.0)
        self.check("r=factorial(1);", 1.0)
        self.check("r=factorial(5);", 120.0)
        self.check("r=factorial(20);", 2432902008176640000.0)
        # 28! is where a plain double product first diverges
        # from the correctly rounded exact factorial.
        self.check("r=factorial(28);",
                   float(math.factorial(28)))
        self.check("r=factorial(170);",
                   float(math.factorial(170)))
        self.check("r=factorial(171);", math.inf)
        self.check("r=factorial(1000);", math.inf)
        self.check("r=factorial(1e300);", math.inf)
        self.check("r=1/factorial(171);", 0.0)
        self.check("x=6; r=factorial(x);", 720.0)
        self.check("r=factorial(5)+factorial(4);", 144.0)
        self.check("function y=f(x), y=factorial(x); end"
                   " r=f(5);", 120.0)

    def test_array_forms(self):
        # Elementwise, shape preserved, in place allowed,
        # empty included -- the _CALL1 array form.
        self.check("a=[0 5;3 28]; b=factorial(a);"
                   " r=b(1,1)*1000000+b(1,2)*1000+b(2,1);",
                   1120006.0)
        self.check("a=[0 5;3 28]; b=factorial(a); r=b(2,2);",
                   float(math.factorial(28)))
        self.check("a=[0 5;3 28]; a=factorial(a); r=a(2,2);",
                   float(math.factorial(28)))
        self.check("a=[170 171]; b=factorial(a); r=b(2);",
                   math.inf)
        self.check("a=zeros(0,3); b=factorial(a);"
                   " r=numel(b);", 0.0)
        # A nested array form is not the elementwise shape
        # and stays with the interpreter.
        self.check("a=[1 2]; b=factorial(a)+1; r=b(2);", 3.0,
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # Shadowing keeps the interpreter's meaning: an
        # array named factorial indexes, a local function
        # wins, a logical input stays with the interpreter.
        self.check("factorial=[10 20 30]; r=factorial(2);",
                   20.0)
        self.check("function y=factorial(x), y=x+100; end"
                   " r=factorial(1);", 101.0)
        self.check("r=factorial(true);", 1.0,
                   path="interpreter")
        # Negative, non-integer and non-finite inputs,
        # wrong arity and a second output error identically
        # in both paths (the compiled binary falls back, the
        # interpreter raises its own error). An invalid
        # array element does the same mid-array.
        for src in ("r=factorial(-1);",
                    "r=factorial(2.5);",
                    "r=factorial(0/0);",
                    "r=factorial(1/0);",
                    "r=factorial(-1/0);",
                    "r=factorial(1+1i);",
                    "r=factorial();",
                    "r=factorial(1,2);",
                    "[a,b]=factorial(5); r=a;",
                    "a=[1 -1]; b=factorial(a); r=b(1);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_exhaustive_domain_standalone(self):
        # The whole finite domain in one standalone run:
        # disp of an integral double is its exact integer
        # digits, so the 172 lines identify every result
        # bit for bit, 171! = Inf included. Expected lines
        # are Python's float of the exact factorial,
        # computed independently of both paths.
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-fact391-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "for k=0:171, disp(factorial(k)), end", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            lines = run.stdout.strip().splitlines()
            self.assertEqual(len(lines), 172)
            for k, line in enumerate(lines):
                if k > 170:
                    self.assertEqual(line.strip(), "Inf")
                else:
                    self.assertEqual(
                        line.strip(),
                        "%.0f" % float(math.factorial(k)),
                        f"factorial({k})")
            # No interpreter to fall back to: an invalid
            # input reports and exits 1 instead of printing
            # a guessed value.
            build_standalone("disp(factorial(-1))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("factorial", run.stderr)
            build_standalone("disp(factorial(5))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(), "120")

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded scalar cases over the full finite
        # range 0..170 in one program; the hash takes each
        # result mod a small prime (fmod of an
        # integer-valued double is exact).
        src = ("s=987654321; h=0;"
               " for k=1:20000,"
               " s=mod(s*48271,2147483647);"
               " h=mod(h*1000003"
               "+mod(factorial(mod(s,171)),1000003),"
               "2147483647);"
               " end r=h;")
        self.check(src)

    def test_seeded_array_bitwise(self):
        # 10,000 seeded elements over 0..170 through the
        # elementwise form, hashed element by element.
        src = ("a=zeros(100,100); s=123456789;"
               " for i=1:10000,"
               " s=mod(s*48271,2147483647);"
               " a(i)=mod(s,171); end"
               " b=factorial(a); h=0;"
               " for i=1:10000,"
               " h=mod(h*1000003+mod(b(i),1000003),"
               "2147483647); end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:5000,"
               " s=s+mod(factorial(mod(k*37,171)),1000003);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-fact391-") as td:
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
        print(f"factorial hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
