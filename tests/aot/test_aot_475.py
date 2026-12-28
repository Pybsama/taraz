#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for csc in the AOT subset (step 475).

csc was not compiled before this step. The scalar
form now compiles as taraz_csc (1.0 / sin(x), libm
sin as sin already uses) and the elementwise-array
form with it; the interpreter is 1 / np.sin(x), so
the shared IEEE division over a bit-identical sin
is bit-exact. Complex/logical/string/arity forms
stay with the interpreter. Catalogued on this
machine: 0 ulp, 0 differing points, on 301,100
seeded (47511) points -- 100,000 uniform [-10, 10],
50,000 uniform [-1000, 1000], 60,000 within
1e-3..1e-16 of a pole k*pi for |k| <= 10, 1e4 and
1e6, 50,000 signed log-uniform [1e3, 1e15], 20,000
signed log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours of the poles k*pi, |k| <= 5 (the 100
neighbours of zero overflow to a same-signed Inf
in both paths).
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
MAX_ULP = 0


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotCsc_475(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                isinstance(value, complex):
            self.assertEqual(complex(value),
                             complex(interp), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
            self.assertLessEqual(
                ulp_diff(value, float(interp)), MAX_ULP, src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)
        return value

    def test_exact_corners(self):
        self.check("r=csc(0);", math.inf)
        self.check("r=csc(-0);", -math.inf)
        self.check("r=csc(pi/2);", 1.0)
        self.check("r=csc(-pi/2);", -1.0)
        self.check("r=csc(pi);", 8165619676597685.0)
        self.check("r=csc(-pi);", -8165619676597685.0)
        self.check("r=csc(2*pi);", -4082809838298842.5)
        self.check("r=csc(1);", 1.1883951057781212)
        self.check("r=csc(-1);", -1.1883951057781212)
        self.check("r=csc(3);", 7.086167395737187)
        self.check("r=csc(1/0);")
        self.check("r=csc(-1/0);")
        self.check("r=csc(0/0);")

    def test_scalar_general(self):
        for x in ("0.1", "0.3", "1.23456789",
                  "-2.3456789", "4.5", "100.5",
                  "123456789.123", "1e15", "1e300",
                  "-1e300", "1e-300", "3.1415926",
                  "3.14159265", "6.2831853",
                  "0.000001", "-0.000001"):
            self.check(f"r=csc({x});")

    def test_array_elementwise(self):
        self.check("a=[pi/2 1; 2 3]; b=csc(a); r=b(1,1);",
                   1.0)
        self.check("a=[pi/2 1; 2 3]; b=csc(a); r=b(2,2);",
                   7.086167395737187)
        self.check("a=[0.5 1.5]; b=csc(a); r=b(2);")

    def test_fallbacks_and_errors(self):
        self.check("r=csc(true);", 1.1883951057781212,
                   path="interpreter")
        self.check("r=csc(false);", math.inf,
                   path="interpreter")
        value, path = run_aot("r=csc(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            complex(0.6215180171704284,
                    -0.30393100162842646))
        self.check("csc=[10 20 30]; r=csc(2);", 20.0)
        for src in ("r=csc('a');", "r=csc();",
                    "r=csc(1,2);", "[x,y]=csc(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-csc-475-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(csc(pi/2)), disp(csc(0)),"
                " disp(csc(-0)), disp(csc(1/0)),"
                " disp(csc(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "Inf", "-Inf", "NaN", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases: x in [0.5, 2.5), y = csc(x)
        # quantized to 2^-20; bit-exact csc makes the
        # fold hash identical in both paths.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.5+mod(s,200000)/100000;"
               " y=csc(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+csc(mod(k,179)/50+0.1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-csc-475-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip())
                    - interp_value),
                max(1.0, abs(interp_value)) * 1e-12)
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
        print(f"csc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
