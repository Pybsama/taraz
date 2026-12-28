#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for sinc (step 631).

MathWorks' sinc(x) is
sin(pi x) / (pi x), elementwise, with
sinc(0) = 1. Every candidate named for
this step (gammaln step 539, psi 551,
erf 463, erfc 539, erfinv 547, expint
555, gamma 467) was already in the
compiled subset by grep, and ellipj and
legendre are multi-output or
matrix-valued, so the step took sinc
instead: documented in DOCS-fa.md and
FUNCTIONS-en.md, present in the
interpreter as np.sinc (complex
included), absent from aot.py by grep.
This step adds no builtin and no ext
file; the one-argument real scalar call
with one requested output compiles, as
taraz_sinc through _CALL1, and so does
the assignment array form b = sinc(a)
with an array variable. A second
requested output, a complex or logical
operand, a string and a wrong arity
stay with the interpreter and its exact
answers and errors. The plain double
form is not compiled: pi x in double
loses the fraction of x whole past
about 1e8, overflows past about
5.7e307 (the interpreter answers NaN at
sinc(1e308)), and leaves a rounding
residue at a nonzero integer
(sinc(1) = 3.8981718325193755e-17 there)
where the true value is 0. The compiled
form reduces first: n the nearest
integer to x, f = x - n exact in long
double (every non-integer double is
below 2^52), sin(pi x) formed as
(-1)^n sin(pi f) in long double and
divided by pi x in long double, rounded
once. Specials: sinc(+-0) is 1, sinc at
every nonzero integer-valued double is
+0, a NaN input keeps its sign, and
sinc(+-Inf) is NaN, as the interpreter
has it. Sweep: 200,000 seeded compiled
points (seed 63111) across central,
tiny, near-integer, large and
near-half-integer regimes; 20,000 of
them (every tenth) checked against
mpmath's sin(pi x) / (pi x) at 80
digits plus the decimal digits of |x|,
max 1 ulp and none over (5 points off
by 1); the remaining 180,000 were not
individually mpmath-checked. On the
18,534 checked points with a nonzero
reference the interpreter differs on
15,474 by up to 15,430,486,455,184,526
ulp near a zero (worst
x = 27689.000000000004, interpreter
-1.2192843778474033e-17 against the
true -1.313871503879415e-16), and on
all 1,466 checked exact-integer points
it answers a nonzero residue where the
compiled form answers the true 0; that
is the interpreter's deviation, not the
compiled form's. The interpreter's
behaviour is unchanged.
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
class TestAotSinc_631(unittest.TestCase):
    def check(self, src, expected=None, path="compiled",
              ulp=0):
        value, got_path = run_aot(src, "r")
        self.assertEqual(got_path, path, src)
        if expected is not None:
            if ulp:
                self.assertLessEqual(
                    ulp_diff(value, expected), ulp, src)
            else:
                self.assertEqual(bits(value),
                                 bits(expected), src)
            return value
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
            self.assertLessEqual(
                ulp_diff(value, float(interp)), 64, src)
        return value

    def test_exact_corners(self):
        # Correctly rounded reference values
        # (mpmath sin(pi x) / (pi x) at 60
        # digits), ulp=1 where the compiled
        # form may sit 1 ulp off.
        for src, want, ulp in (
                ("r=sinc(0);", 1.0, 0),
                ("r=sinc(-0);", 1.0, 0),
                ("r=sinc(1);", 0.0, 0),
                ("r=sinc(-1);", 0.0, 0),
                ("r=sinc(2);", 0.0, 0),
                ("r=sinc(1e308);", 0.0, 0),
                ("r=sinc(5e-324);", 1.0, 0),
                ("r=sinc(0.5);",
                 0.6366197723675814, 1),
                ("r=sinc(-0.5);",
                 0.6366197723675814, 1),
                ("r=sinc(0.25);",
                 0.9003163161571061, 1),
                ("r=sinc(1.5);",
                 -0.2122065907891938, 1),
                ("r=sinc(2.5);",
                 0.12732395447351627, 1),
                ("r=sinc(0.1);",
                 0.983631643083466, 1),
                ("r=sinc(3.7);",
                 -0.06959948848655184, 1),
                ("r=sinc(-0.3);",
                 0.8583936913341398, 1),
                ("r=sinc(10.25);",
                 0.02195893454041722, 1),
                ("r=sinc(100.5);",
                 0.0031672625490924444, 1),
                ("r=sinc(0.001);",
                 0.999998355066745, 1),
                ("r=sinc(123456789.123);",
                 -9.716903017499133e-10, 1)):
            self.check(src, want, ulp=ulp)
        self.check("r=sinc(1/0);")
        self.check("r=sinc(-1/0);")
        self.check("r=sinc(0/0);")

    def test_array_forms(self):
        # Array variable elementwise, in
        # place, a matrix shape preserved, an
        # empty array.
        self.check("a=[0 0.5 1]; b=sinc(a); r=b(2);",
                   0.6366197723675814, ulp=1)
        self.check("a=[0.5 1.5]; b=sinc(a); r=b(2);",
                   -0.2122065907891938, ulp=1)
        self.check("a=[0.2 0.3]; b=sinc(a);"
                   " b=sinc(b); r=b(1);",
                   path="compiled")
        self.check("a=[0.5 1.5;2.5 3.5]; b=sinc(a);"
                   " r=b(2,2);", path="compiled")
        self.check("a=zeros(0,3); b=sinc(a);"
                   " r=size(b,2);", 3.0)
        # A nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[0.5 1.5]; b=sinc(a+1);"
                   " r=b(1);", path="interpreter")
        self.check("b=sinc([0.5 1.5]); r=b(2);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A complex or logical operand stays
        # with the interpreter and its exact
        # answers (the logical sinc(true)
        # keeps the interpreter's residue at
        # the integer 1).
        self.check("r=sinc(1+0i);",
                   path="interpreter")
        self.check("r=sinc(1+1i);",
                   path="interpreter")
        self.check("r=sinc(true);",
                   3.8981718325193755e-17,
                   path="interpreter")
        self.check("a=[true false];"
                   " b=sinc(a); r=b(1);",
                   path="interpreter")
        for src in ("r=sinc('a');",
                    "r=sinc();",
                    "r=sinc(1,2);",
                    "[y,z]=sinc(1); r=y;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("sinc=[10 20 30];"
                   " r=sinc(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sinc-631-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(sinc(0.5)),"
                " disp(sinc(1)),"
                " disp(sinc(0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["0.63662", "0", "1"])
            build_standalone(
                "a=[0 0.5 1]; b=sinc(a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.63662")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " y=sinc(x);",
                     "x=1.11+mod(s,1793)/1000;"
                     " y=sinc(x);"):
            src = ("s=987654321; h=0;"
                   " for k=1:10000,"
                   " s=mod(s*1103515245+12345,2147483648);"
                   " " + expr + self._FOLD +
                   " end r=h;")
            value, path = run_aot(src, "r")
            self.assertEqual(path, "compiled")
            interp = float(
                run_source(src).env["r"].ravel()[0])
            self.assertEqual(value, interp, expr)

    def test_hot_loop_timing(self):
        src = ("s=0; for k=1:30000,"
               " s=s+sinc(0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-sinc-631-") as td:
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
        print(f"sinc hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
