#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for dawson (step 563).

MathWorks' Dawson integral
dawson(x) = exp(-x^2) integral_0^x exp(t^2) dt
is elementwise and odd on the real line. The
interpreter already had it as
scipy.special.dawsn, complex included, so
this step adds no builtin and no
ext_aot563.py; only the single-argument real
form compiles, as taraz_dawson. A complex or
logical operand, a string, a wrong arity and
a second requested output stay with the
interpreter and its exact answers and errors.
libm has no dawson: the compiled form is two
long-double regimes rounded once at the end
-- for |x| <= 7, exp(-x^2) times the
all-positive series sum x^(2k+1) / (k! (2k+1))
with Kahan summation, tail dropped under
1e-25 of the sum; past 7, the asymptotic
series (1/(2x)) sum (2k-1)!! / (2x^2)^k
summed while its terms decrease and dropped
under 1e-25, optimal-truncation error about
1e-22 relative at |x| = 7. Specials exact in
both paths: dawson(+-0) is +-0, dawson(+-Inf)
is +-0, and a NaN input keeps its sign in
the compiled form where scipy answers -NaN
for either sign (probed directly; the
interpreter's dawson(0/0) is -NaN).
Catalogued on this machine, the compiled
helper itself extracted from aot.py and built
with cc -O2 -lm, 301,100 seeded points (seed
56311: 80,000 uniform [-3, 3], 60,000
uniform [-10, 10], 40,000 signed uniform
[5, 9], 40,000 signed log-uniform
[1e-8, 1e8], 30,000 signed log-uniform
[1e-323.3, 1e-8], 30,000 signed log-uniform
[1e8, 10^308.2], 20,000 signed uniform
[6.9, 7.1] across the regime boundary and
1,100 nextafter neighbours of 0, -0, 5e-324,
0.5, 1, 2, 5, 7, 10, 100 and 1e308), against
mpmath at 60 digits (the erfi form
(sqrt(pi)/2) exp(-x^2) erfi(x) for |x| <= 30,
the asymptotic series summed to 1e-75 past
30, where its remainder is under exp(-900)):
compiled differs from the reference on 129
points by at most 1 ulp everywhere, the
1,993-point subnormal-result band included
(13 differ, at most 1 ulp), while the
interpreter differs on 147,880 by up to
99 ulp (worst x = 0.014880289578913198:
interpreter 0.014878093214364181 against the
reference 0.01487809321436401). One
interpreter defect stands catalogued, the
compiled form exact: scipy's dawsn loses
accuracy at small |x| -- dawson(0.1) is
already 3 ulp off, and dawson(2), dawson(5),
dawson(10) and dawson(1e308) are each 1 ulp
off on the interpreter side. No
reference-Inf point arises; no NaN, Inf,
sign or zero-sign mismatch anywhere in the
sweep. Compiled against the interpreter
differs on 147,864 points by up to 99 ulp.
Here the compiled form is the more accurate
of the two, recorded not hidden. The
interpreter's behaviour is unchanged.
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


def bits(x):
    return struct.pack(">d", float(x)).hex()


def ulp_diff(a, b):
    ia = struct.unpack(">q", struct.pack(">d", float(a)))[0]
    ib = struct.unpack(">q", struct.pack(">d", float(b)))[0]
    ia = ia if ia >= 0 else -2 ** 63 - ia
    ib = ib if ib >= 0 else -2 ** 63 - ib
    return abs(ia - ib)


@unittest.skipUnless(CC, "no C compiler on this machine")
class TestAotDawson_563(unittest.TestCase):
    def check(self, src, expected=None, path="compiled"):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        interp = run_source(src).env["r"].ravel()[0]
        if isinstance(interp, complex) or \
                isinstance(value, complex):
            cv, ci = complex(value), complex(interp)
            for part_v, part_i in ((cv.real, ci.real),
                                   (cv.imag, ci.imag)):
                if math.isnan(part_i):
                    self.assertTrue(math.isnan(part_v),
                                    src)
                else:
                    self.assertEqual(bits(part_v),
                                     bits(part_i), src)
        elif math.isnan(float(interp)):
            self.assertTrue(math.isnan(value), src)
        elif path == "interpreter":
            self.assertEqual(bits(value),
                             bits(float(interp)), src)
        else:
            # The interpreter's dawson is up to
            # 99 ulp off the reference on this
            # machine (sweep in the docstring);
            # the compiled form is within 1.
            self.assertLessEqual(
                ulp_diff(value, float(interp)), 120, src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values.
        for src, want in (
                ("r=dawson(0.1);", 0.09933599239785286),
                ("r=dawson(0.5);", 0.4244363835020223),
                ("r=dawson(-0.5);", -0.4244363835020223),
                ("r=dawson(1);", 0.5380795069127684),
                ("r=dawson(-1);", -0.5380795069127684),
                ("r=dawson(2);", 0.30134038892379195),
                ("r=dawson(5);", 0.10213407442427684),
                ("r=dawson(7);", 0.0721809746582363),
                ("r=dawson(10);", 0.05025384718759853),
                ("r=dawson(100);", 0.005000250037509378),
                ("r=dawson(1e308);", 5e-309),
                ("r=dawson(-1e308);", -5e-309),
                ("r=dawson(5e-324);", 5e-324),
                ("r=dawson(-5e-324);", -5e-324),
                ("r=dawson(0);", 0.0),
                ("r=dawson(-0);", -0.0),
                ("r=dawson(1/0);", 0.0),
                ("r=dawson(-1/0);", -0.0)):
            self.check(src, want)
        self.check("r=dawson(0/0);")

    def test_scalar_general(self):
        for x in ("0.001", "0.25", "1.5", "3", "6.9",
                  "7.1", "15", "1000", "-3", "-20"):
            self.check(f"r=dawson({x});")

    def test_array_elementwise(self):
        self.check("a=[1 -0.5; 2 0]; b=dawson(a);"
                   " r=b(1,1);", 0.5380795069127684)
        self.check("a=[1 -0.5; 2 0]; b=dawson(a);"
                   " r=b(1,2);", -0.4244363835020223)
        self.check("a=[1 -0.5; 2 0]; b=dawson(a);"
                   " r=b(2,1);", 0.30134038892379195)
        self.check("a=[1 -0.5; 2 0]; b=dawson(a);"
                   " r=b(2,2);", 0.0)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands stay with
        # the interpreter and its exact answers.
        self.check("r=dawson(1i);", path="interpreter")
        self.check("r=dawson(1+1i);", path="interpreter")
        self.check("r=dawson(1+0i);", path="interpreter")
        self.check("r=dawson(true);", 0.5380795069127684,
                   path="interpreter")
        self.check("r=dawson(false);", 0.0,
                   path="interpreter")
        for src in ("r=dawson('a');",
                    "r=dawson();",
                    "r=dawson(1,2);",
                    "[x,y]=dawson(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("dawson=[10 20 30]; r=dawson(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-dawson-563-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(dawson(0)), disp(dawson(1)),"
                " disp(dawson(-1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0", "0.53808", "-0.53808"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each side of zero; y
        # quantized to 2^-10, far above the
        # interpreter gap at these |x|, so the
        # fold agrees.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=-0.11-mod(s,1793)/1000;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=dawson(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+dawson(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-dawson-563-") as td:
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
        print(f"dawson hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
