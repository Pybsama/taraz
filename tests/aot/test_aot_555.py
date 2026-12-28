#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for expint (step 555).

MathWorks' exponential integral expint(x) is
E1(x), elementwise, with a branch cut on the
negative real axis. The interpreter already
had it as scipy.special.exp1 with the cut
answered -Ei(-x) - i pi, complex included, so
this step adds no builtin and no
ext_aot555.py; only the single-argument real
form compiles, as taraz_expint. A complex or
logical operand, a string, a wrong arity and
a second requested output stay with the
interpreter and its exact answers and errors,
and a negative real operand -- the branch
cut, whose answer is complex -- exits with
the fallback code, as taraz_sqrt and
taraz_log do, so the interpreter's complex
answer stands for the whole program, an
array holding one negative element included.
libm has no E1: the compiled form is long
double throughout, the series
E1(x) = -gamma - ln x
+ sum (-1)^(k+1) x^k / (k k!) for 0 < x <= 2
(cancellation about 26-fold at x = 2, far
inside long-double resolution) and the
continued fraction (modified Lentz)
E1(x) = e^-x / (x + 1 - 1 / (x + 3 - ...))
past 2, about 70 factors at x = 2 and fewer
past it, rounded once at the end, so the
subnormal tail near x = 738 rounds
correctly. Specials exact in both paths:
expint(+-0) is +Inf (the interpreter's
sign-of-zero answer, kept; -0 is not on the
cut), expint(Inf) is +0, and a NaN input
keeps its sign. Catalogued on this machine,
the compiled helper itself built with
cc -O2 -lm, 301,100 seeded points (seed
55511: 80,000 uniform [0, 10], 60,000
uniform [0, 2], 50,000 log-uniform
[1e-8, 1e3], 40,000 uniform [2, 50], 30,000
log-uniform [1e-308, 1e308], 20,000
log-uniform [1e-323.3, 1e-8], 20,000 uniform
[690, 750] across the subnormal tail and
1,100 nextafter neighbours of 0, 5e-324,
1e-8, 0.5, 1, 2, 10, 700, 738, 1e308 and
-0), against mpmath at 60 digits: compiled
differs from the reference on 731 points by
at most 1 ulp everywhere, the 12,468-point
subnormal-result band included (128 differ,
at most 1 ulp), while the interpreter
differs on 121,813 by up to 20 ulp (worst
x = 0.9576851228769216: interpreter
0.2356334557254689 against the reference
0.23563345572546834; at x = 1 the gap is
12 ulp, compiled 0.21938393439552029 the
correctly rounded side against the
interpreter's 0.21938393439552062). The 103
reference-Inf points match in both paths;
no NaN, Inf, sign or zero-sign mismatch
anywhere. Here the compiled form is the
more accurate of the two, recorded not
hidden: the interpreter's exp1 is simply a
~20-ulp implementation on this machine, no
single catastrophic defect. Compiled against
the interpreter differs on 121,773 points by
up to 20 ulp.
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
class TestAotExpint_555(unittest.TestCase):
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
            # The interpreter's exp1 is up to
            # 20 ulp off the reference on this
            # machine (sweep in the docstring);
            # the compiled form is within 1.
            self.assertLessEqual(
                ulp_diff(value, float(interp)), 25, src)
        if expected is not None:
            self.assertEqual(bits(value), bits(expected),
                             src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values;
        # the interpreter sits 12 ulp above at
        # x = 1 and 1 ulp off at x = 2 and at
        # the smallest subnormal, catalogued.
        for src, want in (
                ("r=expint(1);", 0.21938393439552029),
                ("r=expint(2);", 0.04890051070806112),
                ("r=expint(0.5);", 0.5597735947761608),
                ("r=expint(0.1);", 1.8229239584193906),
                ("r=expint(10);", 4.156968929685325e-06),
                ("r=expint(100);",
                 3.683597761682032e-46),
                ("r=expint(5e-324);", 743.8628562564797),
                ("r=expint(738);", 5e-324),
                ("r=expint(739);", 0.0),
                ("r=expint(1e308);", 0.0),
                ("r=expint(0);", math.inf),
                ("r=expint(-0);", math.inf),
                ("r=expint(1/0);", 0.0)):
            self.check(src, want)
        self.check("r=expint(0/0);")
        interp = float(run_source("r=expint(1);")
                       .env["r"].ravel()[0])
        self.assertEqual(
            ulp_diff(0.21938393439552029, interp), 12)

    def test_scalar_general(self):
        for x in ("0.001", "0.25", "1.5", "1.999",
                  "2.001", "3", "5", "50", "700",
                  "1e6"):
            self.check(f"r=expint({x});")

    def test_array_elementwise(self):
        self.check("a=[1 0.5; 2 0]; b=expint(a);"
                   " r=b(1,1);", 0.21938393439552029)
        self.check("a=[1 0.5; 2 0]; b=expint(a);"
                   " r=b(1,2);", 0.5597735947761608)
        self.check("a=[1 0.5; 2 0]; b=expint(a);"
                   " r=b(2,1);", 0.04890051070806112)
        self.check("a=[1 0.5; 2 0]; b=expint(a);"
                   " r=b(2,2);", math.inf)

    def test_fallbacks_and_errors(self):
        # The branch cut, complex and logical
        # operands stay with the interpreter and
        # its exact answers; one negative array
        # element sends the whole program back.
        self.check("r=expint(-1);", path="interpreter")
        self.check("r=expint(-5e-324);",
                   path="interpreter")
        self.check("r=expint(-1/0);",
                   path="interpreter")
        self.check("a=[1 -1]; b=expint(a); r=b(2);",
                   path="interpreter")
        self.check("a=[1 -1]; b=expint(a); r=b(1);",
                   path="interpreter")
        self.check("r=expint(1+1i);", path="interpreter")
        self.check("r=expint(1+0i);", path="interpreter")
        self.check("r=expint(true);",
                   path="interpreter")
        self.check("r=expint(false);", math.inf,
                   path="interpreter")
        for src in ("r=expint('a');",
                    "r=expint();",
                    "r=expint(1,2);",
                    "[x,y]=expint(1); r=x;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("expint=[10 20 30]; r=expint(2);",
                   20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-expint-555-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(expint(0)), disp(expint(-0)),"
                " disp(expint(1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["Inf", "Inf", "0.219384"])
            build_standalone("disp(expint(-1))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            self.assertEqual(
                run.stderr.strip(),
                "taraz: complex result is outside the "
                "standalone numeric subset")

    _FOLD = (" c=mod(floor(pow2(y,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases each side of the series /
        # continued-fraction split; y quantized
        # to 2^-10, far above the 20-ulp
        # interpreter gap, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/1000;",
                     "x=2.11+mod(s,1793)/997;"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr +
                   " y=expint(x);" + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+expint(0.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-expint-555-") as td:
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
        print(f"expint hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
