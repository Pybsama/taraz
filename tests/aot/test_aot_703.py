#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(14, x) polygamma (step 703).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 14 form is psi(14, x) =
-87178291200 sum_{k>=0} 1 / (x + k)^15 for
x > 0. The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663), the
order-5 psi(5, x) (step 667), the
order-6 psi(6, x) (step 671), the
order-7 psi(7, x) (step 675), the
order-8 psi(8, x) (step 679), the
order-9 psi(9, x) (step 683), the
order-10 psi(10, x) (step 687), the
order-11 psi(11, x) (step 691), the
order-12 psi(12, x) (step 695) and the
order-13 psi(13, x) (step 699) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(14, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(14, x) compiles
scalar, as taraz_psi14, and so does the
assignment array form b = psi(14, a)
with an array variable as the second
operand. psi(0, x) through psi(13, x)
keep their existing routes; psi(15, x)
and higher orders, a non-literal order
(a variable or an expression holding 14
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(14) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi14(x) = psi14(x + 1)
- 87178291200 / x^15 up to x >= 16 and
the Bernoulli asymptotic series through
x^-54 in long double for x > 0, and
the reflection psi14(x) =
psi14(1 - x) - 256 pi^15 cos(pi x)
(7436552 + 82096368 cos^2(pi x)
+ 163014240 cos^4(pi x)
+ 79147520 cos^6(pi x)
+ 8714640 cos^8(pi x)
+ 130848 cos^10(pi x)
+ 32 cos^12(pi x)) / sin^15(pi x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (the (-1)^round(x) signs of
cos(pi x) and sin^15(pi x) cancel in
the quotient), so the pole distance
beside a negative integer and the phase
at a large negative half-integer stay
exact, rounded once at the end, with
the overflow beside a pole clamped at
the exact midpoint past DBL_MAX on both
sides. The reflection's two terms
cancel at the one root in each negative
interval; there psi14(1 - x) is at most
|psi14(1)| in magnitude, so the
cancellation's absolute floor is a few
long-double ulps of that, about 2e-8,
and no relative claim stands at the
root itself. Specials as the
interpreter: psi(14, +-0) is -Inf,
psi(14, x) at a negative integer is
-Inf, psi(14, Inf) is -0, psi(14,
-Inf) is -Inf, and a NaN input keeps
its sign. Sweep: 200,000 seeded points
(seed 70314, 20,000 in each regime)
across central positive, (0, 2), tiny
positive with subnormal-adjacent
inputs, large positive, negative
central, near-pole, large negative,
negative half-integer, near-zero and
positive integer/half regimes, the
shipped helper extracted from aot.py
and built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath polygamma(14, x) at 60 digits
(the exact reflection identity with
sin(pi d) and the cosine formed as
sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|), cross-checked
against the direct form on 200 points
in (-100, 0) to 1.92e-60 relative, and
the exact recurrence shift for
|x| < 0.01), 19,964 exact and the rest
1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the 18,243 checked
points with x >= -2e6 the interpreter
(scipy) differs on 8,100, is over 1 ulp
on 2,675 and at worst
1,147,049,408,175,654,374 ulp off (at
x = -1983103.5, its constant
-0.02003156177532451 against the true
-4.27999684664429e-79, the same
constant at every large negative
half-integer measured); the other 1,757
checked points sit at x < -2e6, where
scipy's polygamma is O(|x|) and was not
called: measured on this machine scipy
psi(14, -1000000.5) answers that same
-0.02003156177532451 in 0.024 s (the
true value -6.226933622308148e-75), the
same constant at -10000000.5 in 0.331 s
and at -100000000.5 in 2.577 s, and
gives no answer within a 12 s timeout
at -1000000000.5, so a large negative
argument effectively hangs the
interpreter where the compiled form
answers at once. The interpreter's
behaviour is unchanged. The step-699
guard's pin that psi(14, 2) stays with
the interpreter is superseded by this
step.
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
class TestAotPsi14_703(unittest.TestCase):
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
        # (mpmath polygamma(14, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(14,1);",
                 -87180957830.17207, 1),
                ("r=psi(14,2);",
                 -2666630.1720678452, 1),
                ("r=psi(14,0.5);",
                 -2856658445221248.0, 1),
                ("r=psi(14,-0.5);",
                 -199179648.14708337, 1),
                ("r=psi(14,0.1);",
                 -8.717829119999995e+25, 1),
                ("r=psi(14,-0.1);",
                 8.71782911999995e+25, 1),
                ("r=psi(14,3);",
                 -6159.859567845191, 1),
                ("r=psi(14,-1.5);",
                 -94223.31008360087, 1),
                ("r=psi(14,-2.5);",
                 -616.3326773097233, 1),
                ("r=psi(14,10);",
                 -0.00011629910232646438, 1),
                ("r=psi(14,16);",
                 -1.3003084788174257e-07, 1),
                ("r=psi(14,15.5);",
                 -2.052918807156245e-07, 1),
                ("r=psi(14,100);",
                 -6.673804606315269e-19, 1),
                ("r=psi(14,0.001);",
                 -8.717829119999998e+55, 1),
                ("r=psi(14,1e6);",
                 -6.227064389254573e-75, 1),
                ("r=psi(14,-1000000.5);",
                 -6.226933622308148e-75, 1),
                ("r=psi(14,-1000000000.5);",
                 -6.2270207128217095e-117, 1),
                ("r=psi(14,1e-8);",
                 -8.717829119999997e+130, 1),
                ("r=psi(14,-1e-8);",
                 8.717829119999997e+130, 1),
                ("r=psi(14,123.456);",
                 -3.4477268387178623e-20, 1),
                ("r=psi(14,-3.7);",
                 -6.075586644933742e+18, 1),
                ("r=psi(14,0.25);",
                 -9.360697740935892e+19, 1),
                ("r=psi(14,-0.25);",
                 9.360697088264022e+19, 1),
                ("r=psi(14,0);", -math.inf, 0),
                ("r=psi(14,-0);", -math.inf, 0),
                ("r=psi(14,-1);", -math.inf, 0),
                ("r=psi(14,-2);", -math.inf, 0),
                ("r=psi(14,5e-324);", -math.inf, 0),
                ("r=psi(14,-5e-324);", math.inf, 0),
                ("r=psi(14,1e-60);", -math.inf, 0),
                ("r=psi(14,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(14,0/0);")
        self.check("r=psi(14,1/0);", -0.0)
        self.check("r=psi(14,-1/0);", -math.inf)
        # The one-argument psi(14) is the
        # digamma, still compiled.
        self.check("r=psi(14);", 2.6029180902322224,
                   ulp=1)

    def test_negative_half_integers(self):
        # At a negative half-integer the
        # reflection's cosine is exact zero,
        # so the value is psi14(1 - x); the
        # interpreter answers the constant
        # -0.02003156177532451 at each of
        # these (catalogued in the header),
        # so the compiled form is checked
        # against the true values, not it.
        for src, want in (
                ("r=psi(14,-9.5);",
                 -5.721857628119888e-05),
                ("r=psi(14,-100.5);",
                 -5.412634398582461e-19),
                ("r=psi(14,-1000.5);",
                 -6.1404392520290326e-33)):
            self.check(src, want, ulp=1)
        interp = float(run_source(
            "r=psi(14,-9.5);").env["r"].ravel()[0])
        self.assertEqual(interp, -0.02003156177532451)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(14,a); r=b(2);",
                   -2666630.1720678452, ulp=1)
        self.check("a=[0.5;1]; b=psi(14,a); r=b(2);",
                   -87180957830.17207, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(14,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the first call's
        # results on (-1, 0) are positive and
        # feed the second (a negative result
        # fed back would hang the interpreter
        # check on its O(|x|) path), so
        # agreement with the interpreter
        # within the harness's 64 ulp is the
        # check.
        self.check("a=[-0.25 -0.1]; b=psi(14,a);"
                   " b=psi(14,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(14,a);"
                   " r=size(b,2);", 3.0)
        # The order-13, order-12, order-11,
        # order-10, order-9, order-8, order-7,
        # order-6, order-5, order-4, order-3,
        # order-2, trigamma and digamma array
        # forms still compile.
        for order in (13, 12, 11, 10, 9, 8, 7, 6,
                      5, 4, 3, 2, 1):
            self.check(f"a=[1 2]; b=psi({order},a);"
                       " r=b(1);", path="compiled")
        self.check("a=[1 2]; b=psi(a); r=b(1);",
                   path="compiled")
        # A nested array expression, a
        # literal array and a logical array
        # stay with the interpreter.
        self.check("a=[1 2]; b=psi(14,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(14,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(14,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(16,2);", path="interpreter")
        self.check("r=psi(13,2);")  # compiled since step 699
        self.check("r=psi(12,2);")  # compiled since step 695
        self.check("r=psi(11,2);")  # compiled since step 691
        self.check("r=psi(10,2);")  # compiled since step 687
        self.check("r=psi(9,2);")  # compiled since step 683
        self.check("r=psi(8,2);")  # compiled since step 679
        self.check("r=psi(7,2);")  # compiled since step 675
        self.check("r=psi(6,2);")  # compiled since step 671
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=14; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(7+7,2);",
                   path="interpreter")
        self.check("r=psi(+14,2);",
                   path="interpreter")
        self.check("r=psi(14,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(14,1+0i);",
                   path="interpreter")
        self.check("r=psi(14,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(14,'a');",
                    "r=psi();",
                    "r=psi(14,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(14+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(14,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi14-703-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(14,1)), disp(psi(14,2)),"
                " disp(psi(14,0.5)), disp(psi(14,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-8.7181e+10", "-2.66663e+06",
                 "-2856658445221248", "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(14,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-2.66663e+06")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=3.11+mod(s,1793)/1000;"
                     " y=psi(14,x);",
                     "x=2.11+mod(s,179)/1000;"
                     " y=psi(14,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(14,x);"):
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
               " s=s+psi(14,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi14-703-") as td:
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
        print(f"psi(14,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
