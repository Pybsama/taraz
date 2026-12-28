#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(9, x) polygamma (step 683).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 9 form is psi(9, x) =
362880 sum_{k>=0} 1 / (x + k)^10 for
x > 0. The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663), the
order-5 psi(5, x) (step 667), the
order-6 psi(6, x) (step 671), the
order-7 psi(7, x) (step 675) and the
order-8 psi(8, x) (step 679) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(9, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(9, x) compiles
scalar, as taraz_psi9, and so does the
assignment array form b = psi(9, a)
with an array variable as the second
operand. psi(0, x) through psi(8, x)
keep their existing routes; psi(10, x)
and higher orders, a non-literal order
(a variable or an expression holding 9
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(9) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi9(x) = psi9(x + 1)
+ 362880 / x^10 up to x >= 16 and the
Bernoulli asymptotic series through
x^-39 in long double for x > 0, and
the reflection psi9(x) =
128 pi^10 (62 + 1072 cos^2(pi x)
+ 1452 cos^4(pi x) + 247 cos^6(pi x)
+ 2 cos^8(pi x)) / sin^10(pi x)
- psi9(1 - x) for a negative
non-integer, the sine formed on
d = x - round(x), exact in long
double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (only even powers stand in
the quotient, so the (-1)^round(x)
signs cancel), so the pole distance
beside a negative integer and the
phase at a large negative half-integer
stay exact, rounded once at the end,
with the overflow beside a pole
clamped at the exact midpoint past
DBL_MAX. The reflection subtracts at
most psi9(1) beside a 128 pi^10 * 62
floor, so its cancellation is bounded
and small and psi9 has no real root.
Specials as the interpreter:
psi(9, +-0) is +Inf, psi(9, x) at a
negative integer is +Inf, psi(9, Inf)
is +0, psi(9, -Inf) is +Inf, and a NaN
input keeps its sign. Sweep: 200,000
seeded points (seed 68311) across
central positive, (0, 2), tiny
positive with subnormal-adjacent
inputs, large positive, negative
central, near-pole, large negative,
negative half-integer, near-zero and
positive integer/half regimes, the
shipped helper extracted from aot.py
and built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath polygamma(9, x) at 60 digits
(the exact reflection identity with
sin(pi d) and the cosine formed as
sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|); cross-checked
against the direct form on 200 points
in (-100, 0) to 1.4e-60 relative),
19,975 exact and the rest 1 ulp, none
over; the remaining 180,000 were not
individually mpmath-checked. On the
17,718 checked points with x >= -2e6
the interpreter (scipy) differs on
7,136, is over 1 ulp on 1,664 and at
worst 179,197 ulp off (a subnormal
result at x = 1.2747852466288953e35,
its 4.535103269064e-312 against the
true 4.535104154415e-312; the worst
normal result is 148,830 ulp at
x = 4.94079161069795e34); the other
2,282 checked points sit at x < -2e6,
where scipy's polygamma is O(|x|) and
was not called: measured on this
machine scipy psi(9, -1000000.5)
answers the correct 743190904.7701949
in 0.024 s, the same value at
-10000000.5 in 0.239 s and at
-100000000.5 in 2.596 s, and gives no
answer within a 10 s timeout at
-1000000000.5, so a large negative
argument effectively hangs the
interpreter where the compiled form
answers at once. The interpreter's
behaviour is unchanged. The step-679
guard's pin that psi(9, 2) stays with
the interpreter is superseded by this
step and updated in that file to the
new contract.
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
class TestAotPsi9_683(unittest.TestCase):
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
        # (mpmath polygamma(9, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(9,1);",
                 363240.91142238263, 1),
                ("r=psi(9,2);",
                 360.9114223826268, 1),
                ("r=psi(9,0.5);",
                 371595452.38509744, 1),
                ("r=psi(9,-0.5);",
                 743184572.3850974, 1),
                ("r=psi(9,0.1);",
                 3628800000140126.0, 1),
                ("r=psi(9,-0.1);",
                 3628800001041328.5, 1),
                ("r=psi(9,3);",
                 6.5364223826268075, 1),
                ("r=psi(9,-1.5);",
                 743190865.2794733, 1),
                ("r=psi(9,-2.5);",
                 743190903.3301991, 1),
                ("r=psi(9,10);",
                 6.142419411999387e-05, 1),
                ("r=psi(9,16);",
                 7.687961123259225e-07, 1),
                ("r=psi(9,15.5);",
                 1.0316283645006295e-06, 1),
                ("r=psi(9,100);",
                 4.216463335008115e-14, 1),
                ("r=psi(9,0.001);",
                 3.628799999999999e+35, 1),
                ("r=psi(9,1e6);",
                 4.03201814403024e-50, 1),
                ("r=psi(9,-1000000.5);",
                 743190904.7701949, 1),
                ("r=psi(9,1e-8);",
                 3.6287999999999994e+85, 1),
                ("r=psi(9,-1e-8);",
                 3.6287999999999994e+85, 1),
                ("r=psi(9,123.456);",
                 6.275744818283041e-15, 1),
                ("r=psi(9,-3.7);",
                 61466921305.68419, 1),
                ("r=psi(9,0.25);",
                 380507297956.0487, 1),
                ("r=psi(9,-0.25);",
                 380513704166.2911, 1),
                ("r=psi(9,0);", math.inf, 0),
                ("r=psi(9,-0);", math.inf, 0),
                ("r=psi(9,-1);", math.inf, 0),
                ("r=psi(9,-2);", math.inf, 0),
                ("r=psi(9,5e-324);", math.inf, 0),
                ("r=psi(9,-5e-324);", math.inf, 0),
                ("r=psi(9,1e-60);", math.inf, 0),
                ("r=psi(9,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(9,0/0);")
        self.check("r=psi(9,1/0);", 0.0)
        self.check("r=psi(9,-1/0);", math.inf)
        # The one-argument psi(9) is the
        # digamma, still compiled.
        self.check("r=psi(9);", 2.14064147795561,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(9,a); r=b(2);",
                   360.9114223826268, ulp=1)
        self.check("a=[0.5;1]; b=psi(9,a); r=b(2);",
                   363240.91142238263, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(9,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the first result's
        # rounding is amplified by the second
        # call, so agreement with the
        # interpreter within the harness's
        # 64 ulp is the check.
        self.check("a=[3 1]; b=psi(9,a);"
                   " b=psi(9,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(9,a);"
                   " r=size(b,2);", 3.0)
        # The order-8, order-7, order-6,
        # order-5, order-4, order-3, order-2,
        # trigamma and digamma array forms
        # still compile.
        self.check("a=[1 2]; b=psi(8,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(7,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(6,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(5,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(4,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(3,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(2,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(1,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(a); r=b(1);",
                   path="compiled")
        # A nested array expression, a
        # literal array and a logical array
        # stay with the interpreter.
        self.check("a=[1 2]; b=psi(9,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(9,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(9,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(10,2);")  # compiled since step 687
        self.check("r=psi(8,2);")  # compiled since step 679
        self.check("r=psi(7,2);")  # compiled since step 675
        self.check("r=psi(6,2);")  # compiled since step 671
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=9; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(4+5,2);",
                   path="interpreter")
        self.check("r=psi(+9,2);",
                   path="interpreter")
        self.check("r=psi(9,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(9,1+0i);",
                   path="interpreter")
        self.check("r=psi(9,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(9,'a');",
                    "r=psi();",
                    "r=psi(9,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(9+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(9,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi9-683-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(9,1)), disp(psi(9,2)),"
                " disp(psi(9,0.5)), disp(psi(9,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["363241", "360.911",
                 "3.71595e+08", "Inf"])
            build_standalone(
                "a=[1 2]; b=psi(9,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "360.911")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(9,x);",
                     "x=1.11+mod(s,179)/1000;"
                     " y=psi(9,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(9,x);"):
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
               " s=s+psi(9,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi9-683-") as td:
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
        print(f"psi(9,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
