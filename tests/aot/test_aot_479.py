#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cot in the AOT subset (step 479).

cot was not compiled before this step (deg2rad and
rad2deg already were). The scalar form now compiles
as taraz_cot (1.0 / tan(x), libm tan as tan already
uses) and the elementwise-array form with it; the
interpreter is 1 / np.tan(x). Unlike sin/cos (sec
step 471, csc step 475, both bit-exact), NumPy's tan
and libm tan differ, so cot is catalogued NOT
bit-exact, same standing as erf (<=3 ulp) and gamma
(<=7 ulp): differs on 80,798 of 301,100 seeded
(47911) points, each by at most 4 ulp -- 100,000
uniform [-10, 10], 50,000 uniform [-1000, 1000],
60,000 within 1e-3..1e-16 of a pole k*pi for
|k| <= 10, 1e4 and 1e6, 50,000 signed log-uniform
[1e3, 1e15], 20,000 signed log-uniform [1e15, 1e300],
20,000 signed log-uniform [1e-300, 1e-1] and 1,100
nextafter neighbours of the poles k*pi, |k| <= 5;
no NaN mismatch. Exact corners (0, -0, pi/2, pi,
2*pi, +-Inf, NaN) are bit-exact; cot(pi/4) compiles
to 1.0000000000000002 against the interpreter's 1.
Complex/logical/string/arity forms stay with the
interpreter.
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
MAX_ULP = 4


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotCot_479(unittest.TestCase):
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
        if math.isnan(interp):
            self.assertTrue(math.isnan(value), src)
        else:
            self.assertLessEqual(ulp_diff(value, interp),
                                 max_ulp, src)
        return value

    def test_exact_corners(self):
        self.check("r=cot(0);", math.inf)
        self.check("r=cot(-0);", -math.inf)
        self.check("r=cot(pi/2);", 6.123233995736766e-17)
        self.check("r=cot(-pi/2);", -6.123233995736766e-17)
        self.check("r=cot(pi);", -8165619676597685.0)
        self.check("r=cot(-pi);", 8165619676597685.0)
        self.check("r=cot(2*pi);", -4082809838298842.5)
        self.check("r=cot(1/0);")
        self.check("r=cot(-1/0);")
        self.check("r=cot(0/0);")
        # Catalogued ulp corners: compiled values are
        # 1 ulp off the interpreter at pi/4 and 1.
        self.check_ulp("r=cot(pi/4);")
        self.check_ulp("r=cot(1);")
        self.check_ulp("r=cot(-1);")
        self.check_ulp("r=cot(3);")

    def test_scalar_general(self):
        for x in ("0.1", "0.3", "1.23456789",
                  "-2.3456789", "4.5", "100.5",
                  "123456789.123", "1e15", "1e300",
                  "-1e300", "1e-300", "3.1415926",
                  "3.14159265", "6.2831853",
                  "0.000001", "-0.000001"):
            self.check_ulp(f"r=cot({x});")

    def test_array_elementwise(self):
        self.check("a=[pi/2 1; 2 3]; b=cot(a); r=b(1,1);",
                   6.123233995736766e-17)
        self.check_ulp("a=[pi/2 1; 2 3]; b=cot(a); r=b(2,2);")
        self.check_ulp("a=[0.5 1.5]; b=cot(a); r=b(2);")

    def test_fallbacks_and_errors(self):
        self.check("r=cot(true);", 0.6420926159343308,
                   path="interpreter")
        self.check("r=cot(false);", math.inf,
                   path="interpreter")
        value, path = run_aot("r=cot(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            complex(0.21762156185440273,
                    -0.8680141428959249))
        self.check("cot=[10 20 30]; r=cot(2);", 20.0)
        for src in ("r=cot('a');", "r=cot();",
                    "r=cot(1,2);", "[x,y]=cot(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cot-479-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(cot(0)), disp(cot(-0)),"
                " disp(cot(1/0)), disp(cot(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["Inf", "-Inf", "NaN", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases: x in [0.5, 2.5), y = cot(x)
        # quantized to 2^-20; a <=4 ulp gap cannot flip
        # the floor except on a boundary landing within
        # that distance, none in this batch.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.5+mod(s,200000)/100000;"
               " y=cot(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+cot(mod(k,179)/50+0.1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cot-479-") as td:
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
        print(f"cot hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
