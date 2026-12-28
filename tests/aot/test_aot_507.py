#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sinpi/cospi (step 507).

Neither name existed before this step, in the
interpreter (3885 builtins) or the AOT subset.
MathWorks (R2018b): sinpi(X) computes sin(X*pi)
without explicitly computing X*pi -- sinpi(n)
exactly zero for integers n, sinpi(m/2) +1 or -1
for odd integers m; cospi(m/2) exactly zero for
odd m, cospi(n) +1 or -1 for integers n; complex
X supported. The interpreter (ext_aot507.py) and
the compiled taraz_sinpi / taraz_cospi share one
exact reduction: r = x - 2*rint(x/2), the IEEE
remainder modulo 2, then a quarter turn to an
exact shifted argument of at most 1/4 -- never
sin(M_PI*x) on the raw argument, so a huge
integer-valued double reduces by parity alone.
Integers answer copysign(0, x) for sinpi (odd:
sinpi(-1) = -0, sinpi(3) = +0) and +-1 for
cospi; odd half-integers +-1 for sinpi and +0
for cospi (even); +-Inf and NaN answer NaN.
Complex, logical, string and wrong-arity forms
stay with the interpreter and its exact answers
and errors (complex via the exact real factors
sinpi(a)*cosh(pi*b) + i*cospi(a)*sinh(pi*b) and
its cosine twin).
Catalogued bit-exact against the interpreter on
this machine: 0 ulp and 0 differing points for
each on 301,100 seeded (50711) points -- 100,000
uniform [-10, 10], 50,000 uniform [-1000, 1000],
60,000 within a signed log-uniform [1e-16, 1e-1]
of an integer or half-integer, 50,000 signed
log-uniform [1e3, 1e15], 20,000 signed
log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours of the special points -- no NaN, Inf
or sign mismatch, sign of zero included. Against
mpmath at 60 digits with the same exact
reduction, both paths differ on 49,815 sinpi and
44,019 cospi points by at most 2 ulp each, so
the guard allows 2 ulp where it does not check
bits, against a libm/NumPy pair that disagrees
elsewhere.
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
class TestAotSinpiCospi_507(unittest.TestCase):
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
        # MathWorks' own example, exact in both paths.
        for src, want in (
                ("r=sinpi(0);", 0.0), ("r=sinpi(0.5);", 1.0),
                ("r=sinpi(1);", 0.0), ("r=sinpi(1.5);", -1.0),
                ("r=sinpi(2);", 0.0),
                ("r=cospi(0);", 1.0), ("r=cospi(0.5);", 0.0),
                ("r=cospi(1);", -1.0), ("r=cospi(1.5);", 0.0),
                ("r=cospi(2);", 1.0),
                # sinpi odd, signed zero included;
                # cospi even.
                ("r=sinpi(-0);", -0.0),
                ("r=sinpi(-0.5);", -1.0),
                ("r=sinpi(-1);", -0.0),
                ("r=sinpi(-1.5);", 1.0),
                ("r=sinpi(-2);", -0.0),
                ("r=sinpi(3);", 0.0),
                ("r=sinpi(-3);", -0.0),
                ("r=sinpi(2.5);", 1.0),
                ("r=sinpi(-2.5);", -1.0),
                ("r=cospi(-0);", 1.0),
                ("r=cospi(-0.5);", 0.0),
                ("r=cospi(-1);", -1.0),
                ("r=cospi(-1.5);", 0.0),
                ("r=cospi(3);", -1.0),
                ("r=cospi(-3);", -1.0),
                ("r=cospi(2.5);", 0.0),
                # Huge integer-valued doubles reduce by
                # parity alone.
                ("r=sinpi(1e300);", 0.0),
                ("r=sinpi(-1e300);", -0.0),
                ("r=cospi(1e300);", 1.0),
                ("r=cospi(-1e300);", 1.0),
                ("r=sinpi(4503599627370497);", 0.0),
                ("r=cospi(4503599627370497);", -1.0),
                ("r=cospi(9007199254740992);", 1.0),
                # Subnormal and non-finite.
                ("r=sinpi(5e-324);", 1.5e-323),
                ("r=sinpi(-5e-324);", -1.5e-323),
                ("r=cospi(5e-324);", 1.0),
                ("r=cospi(-5e-324);", 1.0)):
            self.check(src, want)
        for src in ("r=sinpi(1/0);", "r=sinpi(-1/0);",
                    "r=cospi(1/0);", "r=cospi(-1/0);",
                    "r=sinpi(0/0);", "r=cospi(0/0);"):
            self.check(src)

    def test_scalar_general(self):
        for fn in ("sinpi", "cospi"):
            for x in ("0.1", "-0.1", "1/6", "-1/6",
                      "1/3", "-1/3", "0.25", "-0.25",
                      "0.333333333", "-0.777777777",
                      "3.7", "-3.7", "10.25", "-10.75",
                      "123456789.123", "1e15+0.5",
                      "-1e15-0.5", "1e-300", "-1e-300"):
                self.check_ulp(f"r={fn}({x});")

    def test_array_elementwise(self):
        self.check("a=[0 0.5; 1 1.5]; b=sinpi(a);"
                   " r=b(1,2);", 1.0)
        self.check("a=[0 0.5; 1 1.5]; b=sinpi(a);"
                   " r=b(2,2);", -1.0)
        self.check("a=[0 0.5; 1 1.5]; b=cospi(a);"
                   " r=b(2,1);", -1.0)
        self.check("a=[-1 -0]; b=sinpi(a); r=b(1);",
                   -0.0)
        self.check("a=[-1 -0]; b=sinpi(a); r=b(2);",
                   -0.0)
        self.check_ulp("a=[3.7 -3.7]; b=sinpi(a);"
                       " r=b(2);")
        self.check_ulp("a=[3.7 -3.7]; b=cospi(a);"
                       " r=b(1);")

    def test_fallbacks_and_errors(self):
        value, path = run_aot("r=sinpi(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.0, -11.548739357257746))
        value, path = run_aot("r=cospi(0.5+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.0, -11.548739357257746))
        self.check("r=sinpi(true);", 0.0,
                   path="interpreter")
        self.check("r=cospi(true);", -1.0,
                   path="interpreter")
        self.check("r=sinpi(false);", 0.0,
                   path="interpreter")
        self.check("r=cospi(false);", 1.0,
                   path="interpreter")
        self.check("sinpi=[10 20 30]; r=sinpi(2);", 20.0)
        self.check("cospi=[10 20 30]; r=cospi(3);", 30.0)
        for src in ("r=sinpi('a');", "r=cospi('a');",
                    "r=sinpi();", "r=cospi();",
                    "r=sinpi(1,2);", "r=cospi(1,2);",
                    "[x,y]=sinpi(1); r=x;",
                    "[x,y]=cospi(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sinpi-507-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(sinpi(0.5)), disp(sinpi(1)),"
                " disp(sinpi(-1)), disp(cospi(0.5)),"
                " disp(cospi(1)), disp(sinpi(1/0)),"
                " disp(cospi(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                # disp(-0) prints 0; the signed zero itself
                # is bit-checked in test_exact_corners.
                ["1", "0", "0", "0", "-1", "NaN", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases, x in [0, 1), y = sinpi(x) +
        # cospi(x) quantized to 2^-20; a <=2 ulp gap
        # cannot flip the floor except on a boundary
        # landing within that distance, none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=mod(s,1000)/1000;"
               " y=sinpi(x)+cospi(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:10000,"
               " s=s+sinpi(0.1+mod(k,179)/10)"
               "+cospi(0.1+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sinpi-507-") as td:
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
        print(f"sinpi+cospi hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
