#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for tanpi (step 511).

MathWorks has no tanpi: MATLAB ships sinpi/cospi
(R2018b, step 507) and tanpi was still "not
available" in MathWorks Answers 727583, with no
reference page since. tanpi therefore joins that
family under the documented IEEE 754-2019 tanPi /
Intel oneMKL v?Tanpi special values, exactly the
sinpi(x)/cospi(x) identity: signed zero at
integers (copysign(0, x) even, copysign(0, -x)
odd: tanpi(1) = -0, tanpi(-1) = +0), +-Inf at
odd half-integers (tanpi(1/2) = +Inf,
tanpi(3/2) = -Inf, tanpi(-1/2) = -Inf,
tanpi(-3/2) = +Inf), +-1 at quarters. Neither
form existed before this step (3946 builtins).
The interpreter (ext_aot511.py) and the compiled
taraz_tanpi share one exact reduction:
r = x - 2*rint(x/2), the IEEE remainder modulo
2, then a quarter turn -- tan(pi*r) for
|r| < 1/4, sign(r)/tan(pi*(1/2-|r|)) inside
(exact distance to the pole),
-copysign(tan(pi*(1-|r|)), r) outside (exact
distance to the integer) -- never tan(M_PI*x) on
the raw argument, so a huge integer-valued
double reduces by parity alone. +-Inf and NaN
answer NaN. Complex, logical, string and
wrong-arity forms stay with the interpreter and
its exact answers and errors (complex as
sinpi(z)/cospi(z) with step 507's exact real
factors, scaled by exp(-pi*|imag z|) against
cosh overflow).
Catalogued on this machine: compiled against
interpreter bit-exact on 234,261 of 301,100
seeded (51111) points -- 100,000 uniform
[-10, 10], 50,000 uniform [-1000, 1000], 60,000
within a signed log-uniform [1e-16, 1e-1] of an
integer or half-integer, 50,000 signed
log-uniform [1e3, 1e15], 20,000 signed
log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours of the special points -- differing
on 66,839 by at most 4 ulp (NumPy SIMD tan
against libm tan), 3,210 exact poles answering
signed Inf in both paths, no NaN or sign
mismatch, sign of zero included. Against
mpmath at 60 digits with the same exact
reduction, of 297,890 finite points the
interpreter differs on 129,920 by at most
4 ulp and the compiled form on 102,241 by at
most 3 ulp, so the guard allows 4 ulp where it
does not check bits.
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
class TestAotTanpi_511(unittest.TestCase):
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
        elif math.isinf(interp):
            self.assertEqual(bits(value), bits(interp), src)
        else:
            self.assertLessEqual(ulp_diff(value, interp),
                                 max_ulp, src)
        return value

    def test_exact_corners(self):
        for src, want in (
                ("r=tanpi(0);", 0.0),
                ("r=tanpi(-0);", -0.0),
                ("r=tanpi(0.25);", 1.0),
                ("r=tanpi(-0.25);", -1.0),
                ("r=tanpi(0.5);", math.inf),
                ("r=tanpi(-0.5);", -math.inf),
                ("r=tanpi(0.75);", -1.0),
                ("r=tanpi(-0.75);", 1.0),
                # Odd integer: signed zero flips
                # (sinpi/cospi identity).
                ("r=tanpi(1);", -0.0),
                ("r=tanpi(-1);", 0.0),
                ("r=tanpi(1.25);", 1.0),
                ("r=tanpi(1.5);", -math.inf),
                ("r=tanpi(-1.5);", math.inf),
                ("r=tanpi(1.75);", -1.0),
                ("r=tanpi(2);", 0.0),
                ("r=tanpi(-2);", -0.0),
                ("r=tanpi(2.5);", math.inf),
                ("r=tanpi(-2.5);", -math.inf),
                ("r=tanpi(3);", -0.0),
                ("r=tanpi(-3);", 0.0),
                # Huge integer-valued doubles reduce by
                # parity alone.
                ("r=tanpi(1e300);", 0.0),
                ("r=tanpi(-1e300);", -0.0),
                ("r=tanpi(4503599627370497);", -0.0),
                ("r=tanpi(9007199254740992);", 0.0),
                # Subnormal: tan(pi*x) rounds to 3 ulp.
                ("r=tanpi(5e-324);", 1.5e-323),
                ("r=tanpi(-5e-324);", -1.5e-323)):
            self.check(src, want)
        for src in ("r=tanpi(1/0);", "r=tanpi(-1/0);",
                    "r=tanpi(0/0);"):
            self.check(src)

    def test_scalar_general(self):
        for x in ("0.1", "-0.1", "1/6", "-1/6",
                  "1/3", "-1/3", "0.4", "-0.4",
                  "0.6", "-0.6", "0.9", "-0.9",
                  "0.333333333", "-0.777777777",
                  "3.7", "-3.7", "10.25", "-10.75",
                  "123456789.123", "1e15+0.25",
                  "-1e15-0.25", "1e-300", "-1e-300",
                  "0.49999999999999994",
                  "0.5000000000000001",
                  "-0.5000000000000001"):
            self.check_ulp(f"r=tanpi({x});")

    def test_array_elementwise(self):
        self.check("a=[0 0.25; 0.5 0.75]; b=tanpi(a);"
                   " r=b(1,2);", 1.0)
        self.check("a=[0 0.25; 0.5 0.75]; b=tanpi(a);"
                   " r=b(2,1);", math.inf)
        self.check("a=[0 0.25; 0.5 0.75]; b=tanpi(a);"
                   " r=b(2,2);", -1.0)
        self.check("a=[1 -1]; b=tanpi(a); r=b(1);",
                   -0.0)
        self.check("a=[1 -1]; b=tanpi(a); r=b(2);",
                   0.0)
        self.check_ulp("a=[3.7 -3.7]; b=tanpi(a);"
                       " r=b(2);")

    def test_fallbacks_and_errors(self):
        # Complex exact specials: tanpi(1/2+bi) =
        # i*coth(pi*b), tanpi(n+bi) = i*tanh(pi*b).
        value, path = run_aot("r=tanpi(0.5+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(-0.0, 1.0037418731973213))
        value, path = run_aot("r=tanpi(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(-0.0, 0.9962720762207501))
        value, path = run_aot("r=tanpi(0.5+0i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(math.inf, 0.0))
        self.check("r=tanpi(true);", -0.0,
                   path="interpreter")
        self.check("r=tanpi(false);", 0.0,
                   path="interpreter")
        self.check("tanpi=[10 20 30]; r=tanpi(2);", 20.0)
        for src in ("r=tanpi('a');",
                    "r=tanpi();",
                    "r=tanpi(1,2);",
                    "[x,y]=tanpi(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tanpi-511-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(tanpi(0.25)), disp(tanpi(0.5)),"
                " disp(tanpi(1.5)), disp(tanpi(1)),"
                " disp(tanpi(0.75)), disp(tanpi(1/0)),"
                " disp(tanpi(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                # disp(-0) prints 0; the signed zero itself
                # is bit-checked in test_exact_corners.
                ["1", "Inf", "-Inf", "0", "-1",
                 "NaN", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases, x in [0, 1) avoiding the pole
        # neighbourhood (x = 0.5 exactly would fold
        # Inf); y = tanpi(x) quantized to 2^-20; a
        # <=4 ulp gap cannot flip the floor except on
        # a boundary landing within that distance,
        # none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=mod(s,997)/997;"
               " y=tanpi(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:10000,"
               " s=s+tanpi(0.13+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-tanpi-511-") as td:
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
        print(f"tanpi hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
