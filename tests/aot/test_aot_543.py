#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for erfcx (step 543).

MathWorks' scaled complementary error function
erfcx(x) = exp(x^2) * erfc(x), elementwise,
introduced before R2006a. The interpreter
already had it as scipy.special.erfcx, complex
included, so this step adds no builtin and no
ext_aot543.py; the compiled form is
taraz_erfcx. libm has no erfcx, and the plain
double product exp(x*x) * erfc(x) is not it:
the rounding of x*x alone costs about
x^2 * 2^-53 relative (some 500 ulp at x = -26)
and the factors over- and underflow past
|x| ~ 26.6, where the true erfcx is a tame
0.02. So for x <= 26 the product is formed in
long double, expl(x*x) * erfcl(x), rounded
once to double; past 26 the asymptotic series
S / (sqrt(pi) x) with S = sum (-1)^k (2k-1)!!
/ 2^k / x^(2k) for k = 0..12, in long double,
whose first dropped term at x = 26 is under
1e-26 and which stays finite and
subnormal-correct out to the largest double.
No fallback case on the real line; complex,
logical, string and wrong-arity forms stay with
the interpreter and its exact answers and
errors. Corners bit-exact in both paths:
erfcx(+-0) = 1, erfcx(Inf) = +0,
erfcx(-Inf) = Inf, NaN NaN, and the negative
overflow matches (finite at -26.6, Inf from
-26.63 on). Catalogued on this machine, seeded
54311, 301,100 points (80,000 uniform [-6, 6],
60,000 uniform [-2, 2], 50,000 signed uniform
magnitude [2, 10], 40,000 signed uniform
magnitude [10, 28], 40,000 uniform [-0.1, 0.1],
20,000 signed log-uniform magnitude [1e-16, 1],
10,000 log-uniform (28, 1e308] and 1,100
nextafter neighbours): here the compiled form
is the more accurate of the two, recorded not
hidden. Compiled differs from the interpreter
on 209,979 points, by at most 8 ulp on [-2, 2),
32 on [-6, -2), 64 on [-10, -6), 248 on
[-20, -10) and 498 on [-28, -20) -- the
interpreter's negative tail carrying its own
exp(x*x) rounding -- while against mpmath at
60 digits compiled differs on 2,200 points by
at most 1 ulp and the interpreter on 209,911
by at most 499. The Inf counts agree exactly
(1,556 each, the true overflow); no NaN, sign,
Inf or zero-sign mismatch anywhere. In the
subnormal-result band (18 points) compiled
equals the correctly rounded reference on 14
and stands at most 1 subnormal ulp from it,
the interpreter on 15. The compiled form in
the sweep was the taraz_erfcx helper itself,
built with cc -O2 -lm, not a rewrite of it.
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
class TestAotErfcx_543(unittest.TestCase):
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

    def check_ulp(self, src, max_ulp):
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
                ("r=erfcx(0);", 1.0),
                ("r=erfcx(-0);", 1.0),
                ("r=erfcx(1/0);", 0.0),
                ("r=erfcx(-1/0);", math.inf),
                ("r=erfcx(1);", 0.427583576155807),
                ("r=erfcx(-1);", 5.008980080762283),
                ("r=erfcx(100);", 0.005641613782989433),
                ("r=erfcx(-26.63);", math.inf),
                ("r=erfcx(-27);", math.inf),
                ("r=erfcx(-100);", math.inf),
                ("r=erfcx(5e-324);", 1.0),
                ("r=erfcx(-5e-324);", 1.0)):
            self.check(src, want)
        self.check("r=erfcx(0/0);")
        # Catalogued interpreter defect, compiled
        # the accurate side: the negative tail,
        # where its exp(x*x) rounding stands some
        # hundreds of ulp from the true value.
        value, path = run_aot("r=erfcx(-26.6);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(3.894337719605585e+307))
        self.assertNotEqual(
            bits(float(run_source("r=erfcx(-26.6);")
                       .env["r"].ravel()[0])),
            bits(value))
        value, path = run_aot("r=erfcx(26);", "r")
        self.assertEqual(path, "compiled")
        self.assertEqual(bits(value),
                         bits(0.021683584850562907))

    def test_scalar_general(self):
        # Band maxima from the 301,100-point sweep.
        for x in ("0.001", "0.1", "0.5", "1.5",
                  "-0.5", "-1.9"):
            self.check_ulp(f"r=erfcx({x});", 8)
        for x in ("2", "3.7", "5.9"):
            self.check_ulp(f"r=erfcx({x});", 4)
        for x in ("6", "9.9"):
            self.check_ulp(f"r=erfcx({x});", 3)
        for x in ("10", "20", "25.9", "26.1", "100",
                  "1e10", "1e100", "1e308"):
            self.check_ulp(f"r=erfcx({x});", 2)
        for x in ("-3.7", "-5.9"):
            self.check_ulp(f"r=erfcx({x});", 32)
        for x in ("-10", "-20", "-26"):
            self.check_ulp(f"r=erfcx({x});", 498)

    def test_array_elementwise(self):
        self.check("a=[0 1; 2 3]; b=erfcx(a);"
                   " r=b(1,1);", 1.0)
        self.check("a=[0 1; 2 3]; b=erfcx(a);"
                   " r=b(1,2);", 0.427583576155807)
        self.check_ulp("a=[0 1; 2 3]; b=erfcx(a);"
                       " r=b(2,1);", 4)
        self.check_ulp("a=[0 1; 2 3]; b=erfcx(a);"
                       " r=b(2,2);", 4)
        self.check_ulp("a=[0.5 -0.5]; b=erfcx(a);"
                       " r=b(2);", 8)

    def test_fallbacks_and_errors(self):
        # Complex and logical operands stay with the
        # interpreter and its exact answers.
        self.check("r=erfcx(1+1i);", path="interpreter")
        self.check("r=erfcx(true);",
                   0.427583576155807,
                   path="interpreter")
        for src in ("r=erfcx('a');",
                    "r=erfcx();",
                    "r=erfcx(1,2);",
                    "[x,y]=erfcx(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("erfcx=[10 20 30]; r=erfcx(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-erfcx-543-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(erfcx(0)), disp(erfcx(1/0)),"
                " disp(erfcx(-1/0)), disp(erfcx(-27)),"
                " disp(erfcx(0/0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["1", "0", "Inf", "Inf", "NaN"])

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases; y quantized to 2^-10; the
        # few-ulp gap on this band cannot flip the
        # floor except on a boundary landing within
        # that distance, none here.
        src = ("s=987654321; h=0;"
               " for k=1:10000,"
               " s=mod(s*1103515245+12345,2147483648);"
               " x=0.11+mod(s,1793)/1000;"
               " y=erfcx(x);" + self._FOLD +
               " end r=h;")
        value, path = run_aot(src, "r")
        self.assertEqual(path, "compiled")
        interp = float(run_source(src).env["r"].ravel()[0])
        self.assertEqual(value, interp)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+erfcx(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-erfcx-543-") as td:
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
        print(f"erfcx hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
