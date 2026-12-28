#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(10, x) polygamma (step 687).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 10 form is psi(10, x) =
-3628800 sum_{k>=0} 1 / (x + k)^11 for
x > 0. The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663), the
order-5 psi(5, x) (step 667), the
order-6 psi(6, x) (step 671), the
order-7 psi(7, x) (step 675), the
order-8 psi(8, x) (step 679) and the
order-9 psi(9, x) (step 683) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(10, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(10, x) compiles
scalar, as taraz_psi10, and so does the
assignment array form b = psi(10, a)
with an array variable as the second
operand. psi(0, x) through psi(9, x)
keep their existing routes; psi(11, x)
and higher orders, a non-literal order
(a variable or an expression holding 10
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(10) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi10(x) = psi10(x + 1)
- 3628800 / x^11 up to x >= 16 and the
Bernoulli asymptotic series through
x^-42 in long double for x > 0, and
the reflection psi10(x) =
psi10(1 - x) - 256 pi^11 cos(pi x)
(1382 + 7192 cos^2(pi x)
+ 5097 cos^4(pi x) + 502 cos^6(pi x)
+ 2 cos^8(pi x)) / sin^11(pi x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (the (-1)^round(x) signs of
cos(pi x) and sin^11(pi x) cancel), so
the pole distance beside a negative
integer and the phase at a large
negative half-integer stay exact,
rounded once at the end, with the
overflow beside a pole clamped at the
exact midpoint past DBL_MAX on both
sides. The reflection's two terms
cancel at the one root in each
negative interval; there psi10(1 - x)
is at most |psi10(1)| in magnitude, so
the cancellation's absolute floor is a
few long-double ulps of that, about
2e-12, and no relative claim stands at
the root itself. Specials as the
interpreter: psi(10, +-0) is -Inf,
psi(10, x) at a negative integer is
-Inf, psi(10, Inf) is -0, psi(10, -Inf)
is -Inf, and a NaN input keeps its
sign. Sweep: 200,000 seeded points
(seed 68711) across central positive,
(0, 2), tiny positive with
subnormal-adjacent inputs, large
positive, negative central, near-pole,
large negative, negative half-integer,
near-zero and positive integer/half
regimes, the shipped helper extracted
from aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath polygamma(10, x) at 60
digits (the exact reflection identity
with sin(pi d) and the cosine formed as
sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|), cross-checked
against the direct form on 200 points
in (-100, 0) to 1.5e-60 relative, and
the exact recurrence shift for
|x| < 0.01), 19,974 exact and the rest
1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the 17,910 checked
points with x >= -2e6 the interpreter
(scipy) differs on 8,461, is over 1 ulp
on 2,896 and at worst
756,264,778,848,715,404 ulp off (at
x = -1990841.5, its
-1.2981572132870357e-07 against the
true -3.710180938186802e-58; the same
constant answer stands at every large
negative half-integer measured, and
already at x = -995.5 it is
262,390,708,446,468,889 ulp off; the
worst subnormal true result is
1,940,485 ulp at x = 3.0523151293725136e31);
the other 2,090 checked points sit at
x < -2e6, where scipy's polygamma is
O(|x|) and was not called: measured on
this machine scipy psi(10, -1000000.5)
answers the same wrong
-1.2981572132870357e-07 (true
-3.6287637121829514e-55) in 0.046 s,
the same value at -10000000.5 in
0.318 s and at -100000000.5 in 3.631 s,
and gives no answer within a 10 s
timeout at -1000000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-683 guard's pin that
psi(10, 2) stays with the interpreter
is superseded by this step and updated
in that file to the new contract.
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
class TestAotPsi10_687(unittest.TestCase):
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
        # (mpmath polygamma(10, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(10,1);",
                 -3630593.311606629, 1),
                ("r=psi(10,2);",
                 -1793.311606628713, 1),
                ("r=psi(10,0.5);",
                 -7431824508.858769, 1),
                ("r=psi(10,-0.5);",
                 -42108.85876897549, 1),
                ("r=psi(10,0.1);",
                 -3.628800000012727e+17, 1),
                ("r=psi(10,-0.1);",
                 3.6287999998843296e+17, 1),
                ("r=psi(10,3);",
                 -21.43660662871299, 1),
                ("r=psi(10,-1.5);",
                 -156.229596593233, 1),
                ("r=psi(10,-2.5);",
                 -4.026693041232995, 1),
                ("r=psi(10,10);",
                 -5.7675966863222595e-05, 1),
                ("r=psi(10,16);",
                 -4.448741433186512e-07, 1),
                ("r=psi(10,15.5);",
                 -6.167236168406793e-07, 1),
                ("r=psi(10,100);",
                 -3.8135655355681386e-15, 1),
                ("r=psi(10,0.001);",
                 -3.628799999999999e+39, 1),
                ("r=psi(10,1e6);",
                 -3.628818144033264e-55, 1),
                ("r=psi(10,-1000000.5);",
                 -3.6287637121829514e-55, 1),
                ("r=psi(10,1e-8);",
                 -3.628799999999999e+94, 1),
                ("r=psi(10,-1e-8);",
                 3.628799999999999e+94, 1),
                ("r=psi(10,123.456);",
                 -4.59339851929068e-16, 1),
                ("r=psi(10,-3.7);",
                 -2048284893018.7292, 1),
                ("r=psi(10,0.25);",
                 -15220290667405.55, 1),
                ("r=psi(10,-0.25);",
                 15220204428462.791, 1),
                ("r=psi(10,0);", -math.inf, 0),
                ("r=psi(10,-0);", -math.inf, 0),
                ("r=psi(10,-1);", -math.inf, 0),
                ("r=psi(10,-2);", -math.inf, 0),
                ("r=psi(10,5e-324);", -math.inf, 0),
                ("r=psi(10,-5e-324);", math.inf, 0),
                ("r=psi(10,1e-60);", -math.inf, 0),
                ("r=psi(10,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(10,0/0);")
        self.check("r=psi(10,1/0);", -0.0)
        self.check("r=psi(10,-1/0);", -math.inf)
        # The one-argument psi(10) is the
        # digamma, still compiled.
        self.check("r=psi(10);", 2.251752589066721,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(10,a); r=b(2);",
                   -1793.311606628713, ulp=1)
        self.check("a=[0.5;1]; b=psi(10,a); r=b(2);",
                   -3630593.311606629, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(10,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the first result's
        # rounding is amplified by the second
        # call, so agreement with the
        # interpreter within the harness's
        # 64 ulp is the check.
        self.check("a=[3 1]; b=psi(10,a);"
                   " b=psi(10,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(10,a);"
                   " r=size(b,2);", 3.0)
        # The order-9, order-8, order-7,
        # order-6, order-5, order-4, order-3,
        # order-2, trigamma and digamma array
        # forms still compile.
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
        self.check("a=[1 2]; b=psi(10,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(10,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(10,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(11,2);")  # compiled since step 691
        self.check("r=psi(9,2);")  # compiled since step 683
        self.check("r=psi(8,2);")  # compiled since step 679
        self.check("r=psi(7,2);")  # compiled since step 675
        self.check("r=psi(6,2);")  # compiled since step 671
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=10; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(5+5,2);",
                   path="interpreter")
        self.check("r=psi(+10,2);",
                   path="interpreter")
        self.check("r=psi(10,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(10,1+0i);",
                   path="interpreter")
        self.check("r=psi(10,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(10,'a');",
                    "r=psi();",
                    "r=psi(10,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(10+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(10,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi10-687-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(10,1)), disp(psi(10,2)),"
                " disp(psi(10,0.5)), disp(psi(10,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-3.63059e+06", "-1793.31",
                 "-7.43182e+09", "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(10,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-1793.31")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(10,x);",
                     "x=1.11+mod(s,179)/1000;"
                     " y=psi(10,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(10,x);"):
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
               " s=s+psi(10,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi10-687-") as td:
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
        print(f"psi(10,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
