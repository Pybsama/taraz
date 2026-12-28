#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for betaln (step 627).

MathWorks' betaln(a, b) is
log(beta(a, b)), elementwise. Every
candidate named for this step
(erfinv, erfcinv, expint, ellipke,
dawson, fresnelc/s, sinint/cosint)
was already in the compiled subset
by grep, so the step took betaln
instead: documented in DOCS-fa.md
and FUNCTIONS-en.md, present in the
interpreter as scipy.special.betaln
(complex via loggamma), absent from
aot.py by grep. This step adds no
builtin and no ext file; the
two-argument real scalar call with
one requested output compiles, as
taraz_betaln through _CALL2, and so
does the assignment array form
d = betaln(a, b) with an array
variable in either operand, scalar
broadcast or arrays of one shape. A
second requested output, a complex
or logical operand, a string, a
row-against-column table, a nested
array expression and a wrong arity
stay with the interpreter and its
exact answers and errors. The
compiled domain is a, b positive and
finite, plus the NaN and infinite
specials; a non-positive operand
exits with the fallback code, so the
interpreter's log|beta| value and
its Inf at a pole stand for the
whole program; standalone reports
and exits 1. The value is
lgamma(a) + lgamma(b) - lgamma(a+b),
never in double: in long double
below 32 on both sides (the pair
form measured slower than the
interpreter there), and when the
larger operand is
at least 32 the difference
lgamma(a+b) - lgamma(a) is formed
directly by its Stirling form in
long-double pairs (step 615's
machinery), since even pairs cancel
when
a large operand sits beside a small
one (lgamma(1e308) is about 7e310
against a result of -709).
betaln(1, b) and betaln(a, 1) are
-log of the other operand exactly.
Specials as the interpreter: a NaN
in either argument is the canonical
NaN, betaln(Inf, Inf) is NaN, and an
infinite operand beside a positive
one is -Inf. Sweep: 20,000 seeded
compiled points (seed 62711) across
central, tiny, large, extreme-ratio,
near-32 and near-1 regimes; 5,000
of them (every fourth) checked
against mpmath loggamma with the
precision raised by the operand
magnitude (70 digits plus the
decimal digits of lgamma of the
larger operand, up to about 380),
max 1 ulp and none over; the
remaining 15,000 were not
individually mpmath-checked. The
interpreter's scipy value itself is
far off in the large regime: up to
20,073,587 ulp on the checked
points and non-finite on 578 of
5,000 where the true value is
finite (betaln(5e-324, 1) is Inf
there and betaln(1e308, 1e308) is
NaN, where the compiled form gives
the finite true values); that is
the interpreter's deviation, not
the compiled form's. The
interpreter's behaviour is
unchanged.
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
class TestAotBetaln_627(unittest.TestCase):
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
        # (mpmath loggamma, precision raised
        # with the operand magnitude), ulp=1
        # where the compiled form may sit
        # 1 ulp off.
        for src, want, ulp in (
                ("r=betaln(1,1);", 0.0, 0),
                ("r=betaln(1,2);",
                 -0.6931471805599453, 0),
                ("r=betaln(2,1);",
                 -0.6931471805599453, 0),
                ("r=betaln(2,3);",
                 -2.4849066497880004, 1),
                ("r=betaln(3,2);",
                 -2.4849066497880004, 1),
                ("r=betaln(0.5,0.5);",
                 1.1447298858494002, 1),
                ("r=betaln(3,3);",
                 -3.4011973816621555, 1),
                ("r=betaln(2.5,3.5);",
                 -3.301835269962053, 1),
                ("r=betaln(0.1,0.2);",
                 2.6809784793469147, 1),
                ("r=betaln(100,200);",
                 -192.13419227497894, 1),
                ("r=betaln(32,1);",
                 -3.4657359027997265, 0),
                ("r=betaln(5e-324,1);",
                 744.4400719213812, 0),
                ("r=betaln(1,5e-324);",
                 744.4400719213812, 0),
                ("r=betaln(1e308,1);",
                 -709.1962086421661, 0),
                ("r=betaln(1e308,1e308);",
                 -1.3862943611198907e308, 1),
                ("r=betaln(1e308,5e-324);",
                 744.4400719213812, 1),
                ("r=betaln(1/0,2);", -math.inf, 0),
                ("r=betaln(2,1/0);", -math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=betaln(1/0,1/0);")
        self.check("r=betaln(0/0,2);")
        self.check("r=betaln(2,0/0);")

    def test_array_forms(self):
        # Array variable in either operand,
        # scalar broadcast, arrays of one
        # shape, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[2 3]; b=betaln(a,3); r=b(2);",
                   -3.4011973816621555, ulp=1)
        self.check("a=[3 2]; b=betaln(3,a); r=b(2);",
                   -2.4849066497880004, ulp=1)
        self.check("a=[2 3]; c=[3 3];"
                   " b=betaln(a,c); r=b(1);",
                   -2.4849066497880004, ulp=1)
        self.check("a=[0.2 0.3]; b=betaln(a,0.5);"
                   " b=betaln(b,0.5); r=b(1);",
                   path="compiled")
        self.check("a=[2 3;4 5]; b=betaln(a,3);"
                   " r=b(2,2);", path="compiled")
        self.check("a=zeros(0,3); b=betaln(a,3);"
                   " r=size(b,2);", 3.0)
        # A row-against-column table, a
        # nested array expression and a
        # literal array stay with the
        # interpreter.
        self.check("a=[2;3]; c=[3 4];"
                   " d=betaln(a,c); r=d(2,2);",
                   path="interpreter")
        self.check("a=[2 3]; b=betaln(a+1,3);"
                   " r=b(1);", path="interpreter")
        self.check("b=betaln([2 3],3); r=b(2);",
                   path="interpreter")
        # A non-positive element falls back
        # whole.
        self.check("a=[2 0]; b=betaln(a,3); r=b(1);",
                   path="interpreter")

    def test_fallbacks_and_errors(self):
        # A complex or logical operand and a
        # non-positive operand stay with the
        # interpreter and its exact answers.
        self.check("r=betaln(1+0i,2);",
                   path="interpreter")
        self.check("r=betaln(1+1i,2);",
                   path="interpreter")
        self.check("r=betaln(true,2);",
                   path="interpreter")
        self.check("r=betaln(2,true);",
                   path="interpreter")
        self.check("a=[true false];"
                   " b=betaln(a,2); r=b(1);",
                   path="interpreter")
        self.check("r=betaln(0,1);", math.inf,
                   path="interpreter")
        self.check("r=betaln(1,0);", math.inf,
                   path="interpreter")
        self.check("r=betaln(-0.5,1);",
                   0.6931471805599452,
                   path="interpreter")
        self.check("r=betaln(1/0,0);", math.inf,
                   path="interpreter")
        for src in ("r=betaln('a',2);",
                    "r=betaln(2,'a');",
                    "r=betaln();",
                    "r=betaln(2);",
                    "r=betaln(2,3,4);",
                    "[y,z]=betaln(2,3); r=y;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("betaln=[10 20 30];"
                   " r=betaln(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betaln-627-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(betaln(2,3)),"
                " disp(betaln(0.5,0.5)),"
                " disp(betaln(1,1))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-2.48491", "1.14473", "0"])
            build_standalone("disp(betaln(0,1))", out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 1)
            build_standalone(
                "a=[2 3]; b=betaln(a,3); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-3.4012")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=0.11+mod(s,1793)/10000;"
                     " a=1.11+mod(s,1793)/10000;"
                     " y=betaln(x,a);",
                     "x=11.11+mod(s,1793)/10;"
                     " a=1.11+mod(s,1793)/1000;"
                     " y=betaln(x,a);"):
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
               " s=s+betaln(0.11+mod(k,179)/250,"
               " 1.11+mod(k,179)/100);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-betaln-627-") as td:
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
        print(f"betaln hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
