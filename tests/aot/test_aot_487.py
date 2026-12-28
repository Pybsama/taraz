#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for asec/acsc in the AOT subset (step 487).

Neither was compiled before this step (acot, step
483, already was). The scalar forms now compile as
taraz_asec / taraz_acsc (acos(1.0/x) / asin(1.0/x),
libm acos/asin as acos/asin already use) and the
elementwise-array forms with them; the interpreter
is np.arccos(1/x) / np.arcsin(1/x) with complex
promotion, so |x| < 1 (zero included) is a complex
result and the compiled form exits with the domain
fallback there, the interpreter's exact complex
value standing. Unlike sec/csc (bit-exact), NumPy's
arccos/arcsin and libm acos/asin differ, so both
are catalogued NOT bit-exact, same standing as
acot (<=2 ulp), cot (<=4), erf (<=3) and gamma
(<=7): on the same 301,100 seeded (48711) points
-- 100,000 signed uniform [1, 10], 50,000 signed
uniform [1, 1000], 60,000 signed 1 + log-uniform
[1e-16, 1e-3] near +-1, 50,000 signed log-uniform
[1e3, 1e15], 20,000 signed log-uniform
[1e15, 1e300], 20,000 signed uniform [1, 2] and
1,100 nextafter neighbours outward of +-1 --
asec differs on 76,545 points and acsc on 38,603,
each by at most 2 ulp; no NaN mismatch. Exact
corners (+-1, +-Inf, NaN, +-1e300, +-1e308, and
acsc(+-2)) are bit-exact: asec(1) = 0, asec(-1) =
pi, asec(+-Inf) = pi/2, acsc(1) = pi/2, acsc(-1)
= -pi/2, acsc(+Inf) = +0, acsc(-Inf) = -0;
asec(2) compiles 1 ulp above the interpreter
(1.0471975511965979 against 1.0471975511965976).
Complex/logical/string/arity forms and the
|x| < 1 complex domain stay with the interpreter.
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
class TestAotAsecAcsc_487(unittest.TestCase):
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
        self.check("r=asec(1);", 0.0)
        self.check("r=asec(-1);", math.pi)
        self.check("r=asec(-2);", 2.0943951023931957)
        self.check("r=asec(1/0);", math.pi / 2)
        self.check("r=asec(-1/0);", math.pi / 2)
        self.check("r=asec(0/0);")
        self.check("r=asec(1e300);", math.pi / 2)
        self.check("r=asec(-1e300);", math.pi / 2)
        self.check("r=acsc(1);", math.pi / 2)
        self.check("r=acsc(-1);", -math.pi / 2)
        self.check("r=acsc(2);", 0.5235987755982989)
        self.check("r=acsc(-2);", -0.5235987755982989)
        self.check("r=acsc(1/0);", 0.0)
        self.check("r=acsc(-1/0);", -0.0)
        self.check("r=acsc(0/0);")
        self.check("r=acsc(1e300);", 1e-300)
        self.check("r=acsc(-1e300);", -1e-300)
        # Catalogued ulp corner: compiled asec(2) is
        # 1 ulp above the interpreter.
        self.check_ulp("r=asec(2);")
        self.check_ulp("r=asec(3);")
        self.check_ulp("r=acsc(3);")

    def test_scalar_general(self):
        for name in ("asec", "acsc"):
            for x in ("1.000001", "-1.000001", "1.1",
                      "-1.1", "1.23456789", "-2.3456789",
                      "4.5", "-4.5", "100.5", "-100.5",
                      "123456789.123", "1e15", "-1e15",
                      "1e300", "-1e300"):
                self.check_ulp(f"r={name}({x});")

    def test_array_elementwise(self):
        self.check("a=[1 -1; 2 -2]; b=asec(a); r=b(1,2);",
                   math.pi)
        self.check_ulp("a=[1 -1; 2 -2]; b=asec(a); r=b(2,1);")
        self.check("a=[1 -1; 2 -2]; b=acsc(a); r=b(2,2);",
                   -0.5235987755982989)
        self.check_ulp("a=[1.5 -1.5]; b=acsc(a); r=b(2);")
        # One element inside |x| < 1 sends the whole
        # array form back: the interpreter's complex
        # result stands, element for element.
        value, path = run_aot(
            "a=[2 0.5]; b=asec(a); r=b(2);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(value,
                         complex(0.0, -1.3169578969248166))

    def test_fallbacks_and_errors(self):
        # The |x| < 1 complex domain, zero included.
        for src, expected in (
                ("r=asec(0);", complex(0.0, -math.inf)),
                ("r=asec(-0);",
                 complex(math.pi, -math.inf)),
                ("r=asec(0.5);",
                 complex(0.0, -1.3169578969248166)),
                ("r=asec(-0.5);",
                 complex(math.pi, -1.3169578969248166)),
                ("r=acsc(0);",
                 complex(math.pi / 2, math.inf)),
                ("r=acsc(-0);",
                 complex(-math.pi / 2, math.inf)),
                ("r=acsc(0.5);",
                 complex(math.pi / 2,
                         1.3169578969248166)),
                ("r=acsc(-0.5);",
                 complex(-math.pi / 2,
                         1.3169578969248166))):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            self.assertEqual(complex(value), expected, src)
        self.check("r=asec(true);", 0.0,
                   path="interpreter")
        self.check("r=acsc(true);", math.pi / 2,
                   path="interpreter")
        for src, expected in (
                ("r=asec(false);", complex(0.0, -math.inf)),
                ("r=acsc(false);",
                 complex(math.pi / 2, math.inf)),
                ("r=asec(1+1i);",
                 complex(1.118517879643706,
                         0.5306375309525179)),
                ("r=acsc(1+1i);",
                 complex(0.45227844715119064,
                         -0.5306375309525179))):
            value, path = run_aot(src, "r")
            self.assertEqual(path, "interpreter", src)
            self.assertEqual(complex(value), expected, src)
        self.check("asec=[10 20 30]; r=asec(2);", 20.0)
        self.check("acsc=[10 20 30]; r=acsc(3);", 30.0)
        for src in ("r=asec('a');", "r=asec();",
                    "r=asec(1,2);", "[x,y]=asec(2); r=x;",
                    "r=acsc('a');", "r=acsc();",
                    "r=acsc(1,2);", "[x,y]=acsc(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-asec-acsc-487-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(asec(1)), disp(asec(-1)),"
                " disp(acsc(1)), disp(acsc(-1/0)),"
                " disp(asec(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "3.14159", "1.5708", "0", "NaN"])
            # Standalone has no interpreter for the
            # complex domain: it reports and exits 1.
            out2 = os.path.join(td, "prog2")
            build_standalone("disp(asec(0.5))", out2)
            run = subprocess.run([out2], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("complex result", run.stderr)

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases per function: x in [1.5, 3.5),
        # y quantized to 2^-20; a <=2 ulp gap cannot
        # flip the floor except on a boundary landing
        # within that distance, none in these batches.
        for name in ("asec", "acsc"):
            src = ("s=987654321; h=0;"
                   " for k=1:30000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " x=1.5+mod(s,200000)/100000;"
                   f" y={name}(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled", name)
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, name)

    def test_hot_loop_timing(self):
        for name in ("asec", "acsc"):
            src = ("s=0; for k=1:30000,"
                   f" s=s+{name}(1.1+mod(k,179)/50);"
                   " end r=s;")
            interp_value = float(
                run_source(src).env["r"].ravel()[0])
            with tempfile.TemporaryDirectory(
                    prefix=f"taraz-aot-{name}-487-") as td:
                bin_path = compile_binary(src, "r",
                                          workdir=td)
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
                        (time.perf_counter() - start)
                        * 1000.0)
                    start = time.perf_counter()
                    subprocess.run([bin_path],
                                   capture_output=True)
                    binary_times.append(
                        (time.perf_counter() - start)
                        * 1000.0)
                interp_ms = statistics.median(interp_times)
                binary_ms = statistics.median(binary_times)
            print(f"{name} hot loop: interpreter "
                  f"{interp_ms:.1f} ms, binary "
                  f"{binary_ms:.2f} ms, "
                  f"{interp_ms / binary_ms:.1f}x"
                  " (median of 5 interleaved)")
            self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
