#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for cotd in the AOT subset (step 499).

cotd was not compiled before this step (tand, step
423, and secd/cscd, step 495, already were; acotd
still fell back then, compiled step 503). The
scalar form now compiles as
taraz_cotd (1.0 / taraz_tand(x), the step-423
helper with its exact table and modulo-360
reduction) and the elementwise-array form with it;
the interpreter is 1 / tand(x) through the inner
degree builtin with complex promotion, so a complex
operand never reaches the compiled form. The inner
builtin's exact table is the sine/cosine quotient
-- 0 / -1 = -0 at 180 and +Inf at both poles -- so
cotd(180) = -Inf and cotd(270) = +0, where the
public tand sign patch (step 393: tand(180) = +0,
tand(270) = -Inf) would give +Inf and -0 through
1.0 / taraz_tand alone; taraz_cotd restores the
inner table's two signs. No fallback case on the
real line. Catalogued NOT bit-exact, same standing
as tand (<=3 ulp) and cot (<=4): on 301,100 seeded
(49911) points of step 495's distribution --
100,000 uniform [-360, 360], 50,000 uniform
[-36000, 36000], 60,000 within a signed
log-uniform [1e-12, 1e-1] of a multiple of 30 or
45 degrees shifted by up to ten turns, 50,000
signed log-uniform [1e3, 1e15], 20,000 signed
log-uniform [1e15, 1e300], 20,000 signed
log-uniform [1e-300, 1e-1] and 1,100 nextafter
neighbours of the special angles -- cotd differs
on 88,951 points by at most 4 ulp, no NaN or Inf
mismatch, sign of zero included (libm tan against
the interpreter's NumPy SIMD tan, carried through
the shared reciprocal). Corners bit-exact:
cotd(+-0) = cotd(360) = Inf, cotd(30) is the
reciprocal of tand's 0.5/(sqrt(3)/2) table entry,
cotd(45) = 1, cotd(90) = cotd(270) = +0,
cotd(180) = -Inf, cotd(+-Inf) = NaN, NaN stays
NaN. Complex/logical/string/arity forms stay with
the interpreter; acotd was not compiled this step
(compiled step 503, pin below updated then).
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
class TestAotCotd_499(unittest.TestCase):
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
        self.check("r=cotd(0);", math.inf)
        self.check("r=cotd(-0);", math.inf)
        self.check("r=cotd(30);", 1.732050807568877)
        self.check("r=cotd(45);", 1.0)
        self.check("r=cotd(60);", 0.5773502691896258)
        self.check("r=cotd(90);", 0.0)
        self.check("r=cotd(120);", -0.5773502691896258)
        self.check("r=cotd(135);", -1.0)
        self.check("r=cotd(150);", -1.732050807568877)
        # Inner-table signs: -Inf at 180, +0 at 270,
        # not the public tand patch's +Inf / -0.
        self.check("r=cotd(180);", -math.inf)
        self.check("r=cotd(-180);", -math.inf)
        self.check("r=cotd(270);", 0.0)
        self.check("r=cotd(-90);", 0.0)
        self.check("r=cotd(-270);", 0.0)
        self.check("r=cotd(360);", math.inf)
        self.check("r=cotd(540);", -math.inf)
        self.check("r=cotd(1/0);")
        self.check("r=cotd(-1/0);")
        self.check("r=cotd(0/0);")
        self.check("r=cotd(1e300);", math.inf)
        self.check("r=cotd(-1e300);", math.inf)

    def test_scalar_general(self):
        for x in ("1", "-1", "10", "-10",
                  "33.333333333", "-77.777777777",
                  "89.999999", "90.000001",
                  "179.999999", "180.000001",
                  "269.999999", "359.999999",
                  "720.5", "-720.5",
                  "123456789.123", "1e15", "-1e15",
                  "1e300", "-1e300", "1e-300",
                  "-1e-300"):
            self.check_ulp(f"r=cotd({x});")

    def test_array_elementwise(self):
        self.check("a=[0 45; 90 180]; b=cotd(a); r=b(1,2);",
                   1.0)
        self.check("a=[0 45; 90 180]; b=cotd(a); r=b(2,2);",
                   -math.inf)
        self.check("a=[30 60; 270 135]; b=cotd(a);"
                   " r=b(2,1);", 0.0)
        self.check_ulp("a=[10 -10]; b=cotd(a); r=b(2);")
        self.check_ulp("a=[10 -10]; b=cotd(a); r=b(1);")

    def test_fallbacks_and_errors(self):
        value, path = run_aot("r=cotd(1+1i);", "r")
        self.assertEqual(path, "interpreter")
        self.assertEqual(
            complex(value),
            complex(28.642072228673868,
                    -28.65370775699308))
        self.check("r=cotd(true);", 57.28996163075943,
                   path="interpreter")
        self.check("r=cotd(false);", math.inf,
                   path="interpreter")
        # acotd was not compiled this step; compiled
        # step 503, so the pin now expects compiled.
        self.check("r=acotd(1);", 45.0)
        self.check("cotd=[10 20 30]; r=cotd(2);", 20.0)
        for src in ("r=cotd('a');", "r=cotd();",
                    "r=cotd(1,2);", "[x,y]=cotd(2); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cotd-499-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(cotd(45)), disp(cotd(0)),"
                " disp(cotd(180)), disp(cotd(270)),"
                " disp(cotd(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "Inf", "-Inf", "0", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,20)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 30,000 cases, angles in [27, 45) so the
        # answer lies in (1, 2], y quantized to 2^-20;
        # a <=4 ulp gap cannot flip the floor except
        # on a boundary landing within that distance,
        # none in this batch.
        src = ("s=987654321; h=0;"
               " for k=1:30000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=27+mod(s,18000)/1000;"
               " y=cotd(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+cotd(10+mod(k,179)/10);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-cotd-499-") as td:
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
        print(f"cotd hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
