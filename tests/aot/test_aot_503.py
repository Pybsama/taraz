#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for acotd in the AOT subset (step 503).

acotd was not compiled before this step (atand,
step 431, and cotd, step 499, already were; its
interpreter defect -- atan2d(1, 1/x), acotd(0) = 0
and acotd(Inf) = 90 against the documented 90 and
0 -- was fixed step 497). The scalar form now
compiles as taraz_acotd (taraz_atand(1.0 / x), the
step-431 helper over the same IEEE reciprocal) and
the elementwise-array form with it; the interpreter
is atand(1/x) on [-90, 90] -- np.degrees(np.arctan(
1/x)) on the real line, arctan(1/z) * (180/pi) for
complex z, np.degrees being the same once-rounded
180/pi multiplication -- so a complex operand never
reaches the compiled form and acotd(-1) = -45, not
135. No fallback case on the real line.
Catalogued NOT bit-exact, same standing as atand
(<=4 ulp on log-spread points) and cot (<=4): on
301,100 seeded (50311) points -- 100,000 uniform
[-10, 10], 50,000 uniform [-1000, 1000], 60,000
signed log-uniform [1e-16, 1e-3] near zero,
50,000 signed log-uniform [1e3, 1e15], 20,000
signed log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours within 55 steps of +-0, +-1, +-sqrt(3),
+-1/sqrt(3) and +-(2+sqrt(3)) -- acotd differs on
41,409 points by at most 4 ulp, no NaN or Inf
mismatch, sign of zero included (libm atan against
the interpreter's NumPy SIMD arctan, carried
through the shared exact reciprocal). Corners
bit-exact: acotd(0) = 90, acotd(-0) = -90 (the
signed zero carrying through the reciprocal),
acotd(+-1) = +-45, acotd(+Inf) = +0,
acotd(-Inf) = -0, subnormal x saturates to +-90,
acotd(sqrt(3)) = 30.000000000000004, NaN stays
NaN. Complex/logical/string/arity forms stay with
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
class TestAotAcotd_503(unittest.TestCase):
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
        self.check("r=acotd(0);", 90.0)
        # Signed zero carries through the reciprocal:
        # acotd(-0) = atand(-Inf) = -90, not 90.
        self.check("r=acotd(-0);", -90.0)
        self.check("r=acotd(1);", 45.0)
        self.check("r=acotd(-1);", -45.0)
        self.check("r=acotd(2);", 26.56505117707799)
        self.check("r=acotd(-2);", -26.56505117707799)
        self.check("r=acotd(0.5);", 63.43494882292201)
        self.check("r=acotd(20);", 2.862405226111748)
        self.check("r=acotd(-20);", -2.862405226111748)
        self.check("r=acotd(sqrt(3));",
                   30.000000000000004)
        self.check("r=acotd(-sqrt(3));",
                   -30.000000000000004)
        self.check("r=acotd(1/0);", 0.0)
        self.check("r=acotd(-1/0);", -0.0)
        self.check("r=acotd(0/0);")
        self.check("r=acotd(1e-300);", 90.0)
        self.check("r=acotd(-1e-300);", -90.0)
        self.check("r=acotd(5e-324);", 90.0)
        self.check("r=acotd(-5e-324);", -90.0)
        self.check("r=acotd(1e300);",
                   5.729577951308232e-299)
        self.check("r=acotd(-1e300);",
                   -5.729577951308232e-299)
        # Catalogued ulp corner: 59.99999999999999
        # compiled against 60.00000000000001
        # interpreted.
        self.check_ulp("r=acotd(1/sqrt(3));")
        self.check_ulp("r=acotd(-1/sqrt(3));")

    def test_scalar_general(self):
        for x in ("0.1", "-0.1", "0.333333333",
                  "-0.777777777", "3.7", "-3.7",
                  "10", "-10", "33.333333333",
                  "-77.777777777", "0.001", "-0.001",
                  "123456789.123", "1e15", "-1e15",
                  "1e300", "-1e300", "1e-300",
                  "-1e-300"):
            self.check_ulp(f"r=acotd({x});")

    def test_array_elementwise(self):
        self.check("a=[0 1; -1 1/0]; b=acotd(a);"
                   " r=b(1,2);", 45.0)
        self.check("a=[0 1; -1 1/0]; b=acotd(a);"
                   " r=b(2,1);", -45.0)
        self.check("a=[0 1; -1 1/0]; b=acotd(a);"
                   " r=b(2,2);", 0.0)
        self.check("a=[0 -0]; b=acotd(a); r=b(2);",
                   -90.0)
        self.check_ulp("a=[3.7 -3.7]; b=acotd(a);"
                       " r=b(2);")
        self.check_ulp("a=[3.7 -3.7]; b=acotd(a);"
                       " r=b(1);")

    def test_fallbacks_and_errors(self):
        value, path = run_aot("r=acotd(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(31.717474411461005,
                    -23.053499942704928))
        self.check("r=acotd(true);", 45.0,
                   path="interpreter")
        self.check("r=acotd(false);", 90.0,
                   path="interpreter")
        self.check("acotd=[10 20 30]; r=acotd(2);", 20.0)
        for src in ("r=acotd('a');", "r=acotd();",
                    "r=acotd(1,2);",
                    "[x,y]=acotd(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acotd-503-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(acotd(1)), disp(acotd(0)),"
                " disp(acotd(-0)), disp(acotd(-1)),"
                " disp(acotd(1/0)), disp(acotd(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["45", "90", "-90", "-45", "0", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases, x in [0.5, 1.5) so the answer
        # lies in (33.69, 63.44], y quantized to
        # 2^-20; a <=4 ulp gap cannot flip the floor
        # except on a boundary landing within that
        # distance, none in this batch.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.5+mod(s,1000)/1000;"
               " y=acotd(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+acotd(0.1+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acotd-503-") as td:
            bin_path = compile_binary(src, "r", workdir=td)
            out = subprocess.run([bin_path],
                                 capture_output=True,
                                 text=True)
            self.assertLessEqual(
                abs(float(out.stdout.strip()) - interp_value),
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
        print(f"acotd hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
