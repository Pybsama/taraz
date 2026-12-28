#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(13, x) polygamma (step 699).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 13 form is psi(13, x) =
6227020800 sum_{k>=0} 1 / (x + k)^14 for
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
order-11 psi(11, x) (step 691) and the
order-12 psi(12, x) (step 695) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(13, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(13, x) compiles
scalar, as taraz_psi13, and so does the
assignment array form b = psi(13, a)
with an array variable as the second
operand. psi(0, x) through psi(12, x)
keep their existing routes; psi(14, x)
and higher orders, a non-literal order
(a variable or an expression holding 13
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(13) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi13(x) = psi13(x + 1)
+ 6227020800 / x^14 up to x >= 16 and
the Bernoulli asymptotic series through
x^-51 in long double for x > 0, and
the reflection psi13(x) =
256 pi^14 (87376 + 3106644 cos^2(pi x)
+ 11204160 cos^4(pi x)
+ 8495440 cos^6(pi x)
+ 1398000 cos^8(pi x)
+ 32664 cos^10(pi x)
+ 16 cos^12(pi x)) / sin^14(pi x)
- psi13(1 - x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (only even powers stand in
the quotient, so the (-1)^round(x)
signs cancel), so the pole distance
beside a negative integer and the phase
at a large negative half-integer stay
exact, rounded once at the end, with
the overflow beside a pole clamped at
the exact midpoint past DBL_MAX. The
reflection subtracts at most psi13(1)
beside a 256 pi^14 * 87376 floor, so
its cancellation is bounded and small
and psi13 has no real root. Specials as
the interpreter: psi(13, +-0) is +Inf,
psi(13, x) at a negative integer is
+Inf, psi(13, Inf) is +0, psi(13,
-Inf) is +Inf, and a NaN input keeps
its sign. Sweep: 200,000 seeded points
(seed 69913, 20,000 in each regime)
across central positive, (0, 2), tiny
positive with subnormal-adjacent
inputs, large positive, negative
central, near-pole, large negative,
negative half-integer, near-zero and
positive integer/half regimes, the
shipped helper extracted from aot.py
and built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath polygamma(13, x) at 60 digits
(the exact reflection identity with
sin(pi d) and the cosine formed as
sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|), cross-checked
against the direct form on 200 points
in (-100, 0) to 1.91e-60 relative, and
the exact recurrence shift for
|x| < 0.01), 19,974 exact and the rest
1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the 17,490 checked
points with x >= -2e6 the interpreter
(scipy) differs on 7,342, is over 1 ulp
on 1,238 and at worst 2,946,050,286 ulp
off (at x = 6.388912224533701e24, its
3.076557053e-314 against the true
1.621014816e-314, a subnormal true
result); the other 2,510 checked points
sit at x < -2e6, where scipy's
polygamma is O(|x|) and was not called:
measured on this machine scipy
psi(13, -1000000.5) answers
204047060269303.88 in 0.024 s, the same
value at -10000000.5 in 0.241 s and at
-100000000.5 in 2.379 s (the true value
204047060269303.9 at each), and gives
no answer within a 12 s timeout at
-1000000000.5, so a large negative
argument effectively hangs the
interpreter where the compiled form
answers at once. The interpreter's
behaviour is unchanged. The step-695
guard's pin that psi(13, 2) stays with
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
class TestAotPsi13_699(unittest.TestCase):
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
        # (mpmath polygamma(13, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(13,1);",
                 6227402193.410972, 1),
                ("r=psi(13,2);",
                 381393.4109717642, 1),
                ("r=psi(13,0.5);",
                 102023530134651.95, 1),
                ("r=psi(13,-0.5);",
                 204047038921851.94, 1),
                ("r=psi(13,0.1);",
                 6.227020800000012e+23, 1),
                ("r=psi(13,-0.1);",
                 6.227020800000268e+23, 1),
                ("r=psi(13,3);",
                 1326.223471764193, 1),
                ("r=psi(13,-1.5);",
                 204047060252433.2, 1),
                ("r=psi(13,-2.5);",
                 204047060269148.72, 1),
                ("r=psi(13,10);",
                 8.602889425474683e-05, 1),
                ("r=psi(13,16);",
                 1.5577386261956858e-07, 1),
                ("r=psi(13,15.5);",
                 2.380760672131062e-07, 1),
                ("r=psi(13,100);",
                 5.1086289937721385e-18, 1),
                ("r=psi(13,0.001);",
                 6.227020799999999e+51, 1),
                ("r=psi(13,1e6);",
                 4.790047135176649e-70, 1),
                ("r=psi(13,-1000000.5);",
                 204047060269303.9, 1),
                ("r=psi(13,-1000000000.5);",
                 204047060269303.9, 1),
                ("r=psi(13,1e-8);",
                 6.227020799999998e+121, 1),
                ("r=psi(13,-1e-8);",
                 6.227020799999998e+121, 1),
                ("r=psi(13,123.456);",
                 3.2611646426721224e-19, 1),
                ("r=psi(13,-3.7);",
                 1.3019245414258808e+17, 1),
                ("r=psi(13,0.25);",
                 1.6715531682434255e+18, 1),
                ("r=psi(13,-0.25);",
                 1.6715535174521969e+18, 1),
                ("r=psi(13,0);", math.inf, 0),
                ("r=psi(13,-0);", math.inf, 0),
                ("r=psi(13,-1);", math.inf, 0),
                ("r=psi(13,-2);", math.inf, 0),
                ("r=psi(13,5e-324);", math.inf, 0),
                ("r=psi(13,-5e-324);", math.inf, 0),
                ("r=psi(13,1e-60);", math.inf, 0),
                ("r=psi(13,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(13,0/0);")
        self.check("r=psi(13,1/0);", 0.0)
        self.check("r=psi(13,-1/0);", math.inf)
        # The one-argument psi(13) is the
        # digamma, still compiled.
        self.check("r=psi(13);", 2.5259950133091453,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(13,a); r=b(2);",
                   381393.4109717642, ulp=1)
        self.check("a=[0.5;1]; b=psi(13,a); r=b(2);",
                   6227402193.410972, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(13,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the first call's
        # positive results feed the second,
        # so agreement with the interpreter
        # within the harness's 64 ulp is the
        # check.
        self.check("a=[3 1]; b=psi(13,a);"
                   " b=psi(13,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(13,a);"
                   " r=size(b,2);", 3.0)
        # The order-12, order-11, order-10,
        # order-9, order-8, order-7, order-6,
        # order-5, order-4, order-3, order-2,
        # trigamma and digamma array forms
        # still compile.
        self.check("a=[1 2]; b=psi(12,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(11,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(10,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(9,a); r=b(1);",
                   path="compiled")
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
        self.check("a=[1 2]; b=psi(13,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(13,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(13,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(15,2);", path="interpreter")
        self.check("r=psi(14,2);")  # compiled since step 703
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
        self.check("k=13; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(6+7,2);",
                   path="interpreter")
        self.check("r=psi(+13,2);",
                   path="interpreter")
        self.check("r=psi(13,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(13,1+0i);",
                   path="interpreter")
        self.check("r=psi(13,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(13,'a');",
                    "r=psi();",
                    "r=psi(13,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(13+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(13,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi13-699-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(13,1)), disp(psi(13,2)),"
                " disp(psi(13,0.5)), disp(psi(13,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["6.2274e+09", "381393",
                 "1.02024e+14", "Inf"])
            build_standalone(
                "a=[1 2]; b=psi(13,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "381393")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=3.11+mod(s,1793)/1000;"
                     " y=psi(13,x);",
                     "x=2.11+mod(s,179)/1000;"
                     " y=psi(13,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(13,x);"):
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
               " s=s+psi(13,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi13-699-") as td:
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
        print(f"psi(13,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
