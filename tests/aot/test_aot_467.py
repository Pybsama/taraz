#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for gamma in the AOT subset (step 467).

gamma was not compiled before this step. The scalar
form now compiles as taraz_gamma (libm tgamma direct,
Inf at the non-positive integers where the interpreter
-- scipy.special.gamma -- answers Inf and tgamma NaN
at -1, -2, ...), and the elementwise-array form with
it. Complex/logical/string/arity forms stay with the
interpreter. Catalogued libm-vs-SciPy on this machine:
differs on 134,816 of 200,000 seeded (46711) uniform
(0, 20] points and 350,403 of 599,995 finite grid
points in [-5, 5], each by at most 7 ulp. erfc (at
most 67 ulp) and gammaln (at most 88,231 ulp) were
measured and rejected this step.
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
MAX_ULP = 7


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotGamma_467(unittest.TestCase):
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
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)
        return value

    def check_ulp(self, src, max_ulp=MAX_ULP):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, "compiled", src)
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertLessEqual(ulp_diff(value, interp),
                             max_ulp, src)
        return value

    def test_exact_corners(self):
        self.check("r=gamma(1);", 1.0)
        self.check("r=gamma(2);", 1.0)
        self.check("r=gamma(5);", 24.0)
        self.check("r=gamma(0);", math.inf)
        self.check("r=gamma(-0);", math.inf)
        self.check("r=gamma(-1);", math.inf)
        self.check("r=gamma(-2);", math.inf)
        self.check("r=gamma(-100);", math.inf)
        self.check("r=gamma(1/0);", math.inf)
        self.check("r=gamma(172);", math.inf)
        self.check("r=gamma(0/0);")
        self.check_ulp("r=gamma(0.5);")
        self.check_ulp("r=gamma(171);")
        self.check_ulp("r=gamma(-0.5);")
        self.check_ulp("r=gamma(1.5);")

    def test_scalar_general(self):
        for x in ("0.1", "0.3", "0.9", "1.23456789",
                  "-2.3456789", "4.5", "10.5", "100.5",
                  "-0.1", "-1.5", "-3.25", "0.001"):
            self.check_ulp(f"r=gamma({x});")

    def test_array_elementwise(self):
        self.check("a=[1 2; 5 0]; b=gamma(a); r=b(2,1);",
                   24.0)
        self.check("a=[1 2; 5 0]; b=gamma(a); r=b(2,2);",
                   math.inf)
        self.check_ulp("a=[0.5 1.5]; b=gamma(a); r=b(2);")

    def test_fallbacks_and_errors(self):
        self.check("r=gamma(true);", 1.0,
                   path="interpreter")
        value, path = run_aot("r=gamma(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            complex(0.49801566811835474,
                    -0.15494982830181012))
        self.check("gamma=[10 20 30]; r=gamma(2);", 20.0)
        for src in ("r=gamma('a');", "r=gamma();",
                    "r=gamma(1,2);", "[x,y]=gamma(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gamma-467-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(gamma(5)), disp(gamma(0)),"
                " disp(gamma(-1)), disp(gamma(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["24", "Inf", "Inf", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases: x in (0, 2], y = gamma(x)
        # quantized to 2^-20; a <=7 ulp gap cannot flip
        # the floor except on a boundary landing within
        # that distance, none in this batch.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.01+mod(s,199000)/100000;"
               " y=gamma(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+gamma(0.5+mod(k,179)/50);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-gamma-467-") as td:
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
        print(f"gamma hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
