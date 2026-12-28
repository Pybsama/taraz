#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for acot in the AOT subset (step 483).

acot was not compiled before this step (cot, step
479, already was). The scalar form now compiles as
taraz_acot (atan2(1.0, x), libm atan2 as atan2
already uses) and the elementwise-array form with
it; the interpreter is np.arctan2(1, x) on the real
line, range (0, pi), and pi/2 - atan(z) for complex
z. Unlike sec/csc (bit-exact), NumPy's arctan2 and
libm atan2 differ, so acot is catalogued NOT
bit-exact, same standing as cot (<=4 ulp), erf
(<=3 ulp) and gamma (<=7 ulp): differs on 69,334
of 301,100 seeded (48311) points, each by at most
2 ulp -- 100,000 uniform [-10, 10] (29,592 differ,
max 2 ulp), 50,000 uniform [-1000, 1000] (13,251,
1 ulp), 60,000 signed log-uniform [1e-16, 1e-3]
near zero (16,484, 1 ulp), 50,000 signed
log-uniform [1e3, 1e15] (9,712, 1 ulp), 20,000
signed log-uniform [1e15, 1e300] (12, 1 ulp),
20,000 signed log-uniform [1e-300, 1e-1] (283,
1 ulp) and 1,100 nextafter neighbours of +-0 plus
the +-Inf/+-0/+-1/NaN/+-1e308/pi specials (0
differ); no NaN mismatch. Exact corners (0, -0, 1,
-1, +-Inf, NaN, +-1e300, +-1e-300) are bit-exact:
acot(+-0) = pi/2, acot(+Inf) = +0, acot(-Inf) =
pi; acot(2) compiles 1 ulp below the interpreter
(0.4636476090008061 against 0.46364760900080615).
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
MAX_ULP = 2


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotAcot_483(unittest.TestCase):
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
        self.check("r=acot(0);", math.pi / 2)
        self.check("r=acot(-0);", math.pi / 2)
        self.check("r=acot(1);", math.pi / 4)
        self.check("r=acot(-1);", 2.356194490192345)
        self.check("r=acot(1/0);", 0.0)
        self.check("r=acot(-1/0);", math.pi)
        self.check("r=acot(0/0);")
        self.check("r=acot(1e300);", 1e-300)
        self.check("r=acot(-1e300);", math.pi)
        self.check("r=acot(1e-300);", math.pi / 2)
        self.check("r=acot(-1e-300);", math.pi / 2)
        # Catalogued ulp corner: compiled acot(2) is
        # 1 ulp below the interpreter.
        self.check_ulp("r=acot(2);")
        self.check_ulp("r=acot(-2);")
        self.check_ulp("r=acot(3);")

    def test_scalar_general(self):
        for x in ("0.1", "0.3", "0.760986892451756",
                  "1.23456789", "-2.3456789", "4.5",
                  "100.5", "-100.5", "123456789.123",
                  "1e15", "-1e15", "1e300", "-1e300",
                  "0.000001", "-0.000001",
                  "1e-16", "-1e-16"):
            self.check_ulp(f"r=acot({x});")

    def test_array_elementwise(self):
        self.check("a=[0 1; -1 2]; b=acot(a); r=b(1,1);",
                   math.pi / 2)
        self.check("a=[0 1; -1 2]; b=acot(a); r=b(1,2);",
                   math.pi / 4)
        self.check_ulp("a=[0 1; -1 2]; b=acot(a); r=b(2,2);")
        self.check_ulp("a=[0.5 1.5]; b=acot(a); r=b(2);")

    def test_fallbacks_and_errors(self):
        self.check("r=acot(true);", 0.7853981633974483,
                   path="interpreter")
        self.check("r=acot(false);", 1.5707963267948966,
                   path="interpreter")
        value, path = run_aot("r=acot(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            value,
            complex(0.5535743588970452,
                    -0.40235947810852507))
        self.check("acot=[10 20 30]; r=acot(2);", 20.0)
        for src in ("r=acot('a');", "r=acot();",
                    "r=acot(1,2);", "[x,y]=acot(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acot-483-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(acot(0)), disp(acot(-0)),"
                " disp(acot(1/0)), disp(acot(-1/0)),"
                " disp(acot(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1.5708", "1.5708", "0", "3.14159",
                 "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases: x in [0.5, 2.5), y = acot(x)
        # quantized to 2^-20; a <=2 ulp gap cannot flip
        # the floor except on a boundary landing within
        # that distance, none in this batch.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.5+mod(s,200000)/100000;"
               " y=acot(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+acot(mod(k,179)/50+0.1);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-acot-483-") as td:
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
        print(f"acot hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
