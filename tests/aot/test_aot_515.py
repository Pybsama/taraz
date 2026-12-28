#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sech (step 515).

MathWorks' hyperbolic secant: sech(x) =
1/cosh(x) = 2/(e^x + e^-x), elementwise, real
and complex inputs, introduced before R2006a.
The interpreter already had it as 1 / np.cosh(x)
(complex included), so this step adds no builtin
(3975 before and after); the compiled form is
taraz_sech, the same division over libm cosh,
as sec (step 471) does over cos. Specials are
exact in both paths: sech(+-0) = 1,
sech(+-Inf) = +0, NaN stays NaN, subnormal
inputs answer 1. Complex, logical, string and
wrong-arity forms stay with the interpreter and
its exact answers and errors.
Catalogued on this machine: compiled against
interpreter differing on 69,374 of 301,100
seeded (51511) points -- 100,000 uniform
[-10, 10], 50,000 uniform [-100, 100], 60,000
signed log-uniform [1e-16, 1], 50,000 signed
uniform [100, 760], 20,000 signed log-uniform
[1e3, 1e300], 20,000 signed log-uniform
[1e-300, 1e-1] and 1,100 nextafter neighbours
of +-0, +-0.5, +-1, +-20, +-100 and the
thresholds near 708.396, 710.476, 745.133,
745.826 and 760 -- by at most 4 ulp (NumPy cosh
against libm cosh), no NaN, negative or
signed-zero mismatch, so the guard allows 4 ulp
where it does not check bits. Against mpmath at
60 digits, outside one shared tail the compiled
form differs on 77,814 points by at most 2 ulp
and the interpreter on 102,498 by at most 4.
The shared tail: cosh overflows past |x| about
710.476, so on 2,880 sweep points with |x| in
[710.476, 745.826] both paths answer +0 while
the true sech is still a nonzero subnormal (at
most 1,125,899,906,842,585 subnormal ulp from
the reference). The exp form
2e^-|x|/(1 + e^-2|x|) that would keep that tail
measured at most 2 ulp from mpmath over the
whole sweep and was rejected: compiling must
not change a program's behaviour against the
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
class TestAotSech_515(unittest.TestCase):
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
                ("r=sech(0);", 1.0),
                ("r=sech(-0);", 1.0),
                ("r=sech(1/0);", 0.0),
                ("r=sech(-1/0);", 0.0),
                ("r=sech(5e-324);", 1.0),
                ("r=sech(-5e-324);", 1.0),
                ("r=sech(1e-300);", 1.0),
                # Shared tail: cosh overflows, both
                # paths answer +0 (catalogued above).
                ("r=sech(720);", 0.0),
                ("r=sech(-720);", 0.0),
                ("r=sech(745);", 0.0),
                ("r=sech(1e300);", 0.0),
                ("r=sech(-1e300);", 0.0)):
            self.check(src, want)
        self.check("r=sech(0/0);")

    def test_scalar_general(self):
        for x in ("0.1", "-0.1", "0.5", "-0.5",
                  "1", "-1", "2", "-2",
                  "3.7", "-3.7", "10.25", "-10.75",
                  "20", "-20", "100", "-100",
                  "350", "-350", "700", "-700",
                  "710", "-710", "0.333333333",
                  "-0.777777777", "123.456",
                  "-123.456"):
            self.check_ulp(f"r=sech({x});")
        # Even symmetry, bit-exact in the compiled
        # form (cosh's own).
        pos, _ = run_aot("r=sech(3.7);", "r")
        neg, _ = run_aot("r=sech(-3.7);", "r")
        self.assertEqual(bits(pos), bits(neg))

    def test_array_elementwise(self):
        self.check("a=[0 1; 2 3]; b=sech(a);"
                   " r=b(1,1);", 1.0)
        self.check_ulp("a=[0 1; 2 3]; b=sech(a);"
                       " r=b(2,2);")
        self.check_ulp("a=[3.7 -3.7]; b=sech(a);"
                       " r=b(2);")
        self.check("a=[720 -720]; b=sech(a); r=b(1);",
                   0.0)
        self.check("a=[720 -720]; b=sech(a); r=b(2);",
                   0.0)

    def test_fallbacks_and_errors(self):
        value, path = run_aot("r=sech(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(0.4983370305551869,
                    -0.5910838417210451))
        value, path = run_aot("r=sech(0+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(complex(value),
                         complex(1.8508157176809255, 0.0))
        self.check("r=sech(false);", 1.0,
                   path="interpreter")
        value, path = run_aot("r=sech(true);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            bits(value), bits(0.6480542736638855))
        self.check("sech=[10 20 30]; r=sech(2);", 20.0)
        for src in ("r=sech('a');",
                    "r=sech();",
                    "r=sech(1,2);",
                    "[x,y]=sech(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sech-515-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(sech(0)), disp(sech(1/0)),"
                " disp(sech(-1/0)), disp(sech(720)),"
                " disp(sech(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "0", "0", "0", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases, x in [0, 17.9]; y = sech(x)
        # quantized to 2^-20; a <=4 ulp gap cannot
        # flip the floor except on a boundary
        # landing within that distance, none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=mod(s,1793)/100;"
               " y=sech(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:10000,"
               " s=s+sech(0.13+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sech-515-") as td:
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
        print(f"sech hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
