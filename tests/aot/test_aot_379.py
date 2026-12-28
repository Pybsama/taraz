#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for fix/hypot in the AOT subset (step 379).

fix (scalar and elementwise array form, via
_CALL1 -> C trunc, the interpreter's np.trunc)
and scalar hypot (via _CALL2 -> C hypot; the
interpreter is np.hypot(abs(x),abs(y)), bit-equal
to libm hypot on 200,000 seeded pairs probed
before implementation) were uncompiled:
r=fix(-1.7), r=hypot(3,4) and b=fix(a) all fell
back. Array hypot stays with the interpreter.
"""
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
class TestAotFixHypot379(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = float(run_source(src).env["r"].ravel()[0])
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
            return
        self.assertEqual(bits(value), bits(interp), src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected), src)

    def test_scalar_forms(self):
        self.check("r=fix(-1.7);", -1.0)
        self.check("r=fix(1.9999999999999998);", 1.0)
        self.check("r=1/fix(-0.5);", -math.inf)
        self.check("r=fix(1/0);", math.inf)
        self.check("r=fix(-1/0);", -math.inf)
        self.check("r=fix(0/0);")
        self.check("r=fix(5e-324);", 0.0)
        self.check("r=fix(-5e-324);", -0.0)
        self.check("r=hypot(3,4);", 5.0)
        self.check("r=hypot(-3,-4);", 5.0)
        self.check("r=hypot(0,0);", 0.0)
        self.check("r=hypot(1e200,1e200);")
        self.check("r=hypot(5e-324,0);", 5e-324)
        self.check("r=hypot(1/0,0/0);", math.inf)
        self.check("r=hypot(0/0,1);")
        self.check("x=1.7; r=fix(x)+hypot(x,2.4);")
        self.check("function y=f(x), y=fix(x)+hypot(x,1); end"
                   " r=f(-2.7);")

    def test_elementwise_fix(self):
        self.check("a=[-1.7 2.9 -0.5; 0.5 -2.5 1e15];"
                   " b=fix(a);"
                   " r=b(1,1)*100+b(1,2)*10+b(2,3)"
                   "+size(b,1)*1000+size(b,2);")
        self.check("a=[-1.7 2.9]; a=fix(a); r=a(1)*10+a(2);",
                   -8.0)
        self.check("a=[1/0 -1/0]; b=fix(a); r=b(1);",
                   math.inf)

    def test_fallbacks_and_errors(self):
        # Array hypot and shadowing stay interpreter.
        self.check("a=[3 6]; b=[4 8]; c=hypot(a,b); r=c(2);",
                   10.0, path="interpreter")
        self.check("fix=[10 20 30]; r=fix(2);", 20.0)
        self.check("function y=hypot(x), y=x+100; end"
                   " r=hypot(5);", 105.0)
        # fix(1,2) silently ignores the extra arg in
        # the interpreter (pre-existing, not AOT's);
        # it falls back and keeps that behaviour.
        self.check("r=fix(1,2);", 1.0, path="interpreter")
        for src in ("r=hypot(1);",
                    "r=hypot(1,2,3);"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_seeded_batch_bitwise(self):
        # 20,000 seeded scalar cases in one program;
        # exact-integer hash of fix/hypot results.
        src = ("s=987654321; h=0;"
               " for k=1:20000,"
               " s=mod(s*48271,2147483647);"
               " x=(mod(s,2000001)-1000000)/997;"
               " s=mod(s*48271,2147483647);"
               " y=(mod(s,2000001)-1000000)/613;"
               " h=mod(h*1000003+fix(x*1000)+1000000"
               "+mod(round(hypot(x,y)*1000000),"
               "2147483647),2147483647);"
               " end r=h;")
        self.check(src)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:200000,"
               " x=1+k/1000000;"
               " s=s+fix(x*7.3)+hypot(x,2.5); end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-fixhypot379-") as td:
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
        print(f"fix/hypot hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
