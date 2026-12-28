#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(6, x) polygamma (step 671).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 6 form is psi(6, x) =
-720 sum_{k>=0} 1 / (x + k)^7 for x > 0.
The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663) and the
order-5 psi(5, x) (step 667) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(6, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(6, x) compiles
scalar, as taraz_psi6, and so does the
assignment array form b = psi(6, a)
with an array variable as the second
operand. psi(0, x) through psi(5, x)
keep their existing routes and
psi(7, x) compiles since step 675;
psi(8, x) and higher orders, a
non-literal order
(a variable or an expression holding 6
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(6) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi6(x) = psi6(x + 1)
- 720 / x^7 up to x >= 16 and the
Bernoulli asymptotic series through
x^-32 in long double for x > 0, and
the reflection psi6(x) =
psi6(1 - x) - 16 pi^7 cos(pi x)
(17 + 26 cos^2(pi x) + 2 cos^4(pi x))
/ sin^7(pi x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (the (-1)^round(x) signs of
the cosine and sin^7 cancel in the
quotient), so the pole distance beside
a negative integer and the phase at a
large negative half-integer stay exact,
rounded once at the end, with the
overflow beside a pole clamped at the
exact midpoint past DBL_MAX on both
sides. The reflection's two terms
cancel at the one root in each
negative interval; there psi6(1 - x)
is at most |psi6(1)| in magnitude (and
under |psi6(2)| past the first
interval), so the cancellation's
absolute floor is a few long-double
ulps of that, about 1e-16, and no
relative claim stands at the root
itself. Specials as the interpreter:
psi(6, +-0) is -Inf, psi(6, x) at a
negative integer is -Inf, psi(6, Inf)
is -0, psi(6, -Inf) is -Inf, and a NaN
input keeps its sign. Sweep: 200,000
seeded points (seed 67111) across
central positive, (0, 2), tiny
positive with subnormal-adjacent
inputs, large positive, negative
central, near-pole, large negative,
negative half-integer, near-zero and
positive integer/half regimes, the
shipped helper extracted from aot.py
and built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath polygamma(6, x) at 60 digits
(the exact reflection identity with
sin(pi d) and the cosine formed as
sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|); cross-checked
against the direct form on 200 points
in (-100, 0) to 9.9e-61 relative),
19,982 exact and the rest 1 ulp, none
over; the remaining 180,000 were not
individually mpmath-checked. On the
17,596 checked points with x >= -2e6
the interpreter (scipy) differs on
7,986, is over 1 ulp on 2,635 and at
worst 359,830,354,712,303,087 ulp off
(x = -1972105.5, its
-2.2812063560208745e-12 against the
true -2.039856983260362e-36); the
other 2,404 checked points sit at
x < -2e6, where scipy's polygamma is
O(|x|) and was not called: measured on
this machine psi(6, -1000000.5) takes
the interpreter 0.025 s, psi(6,
-10000000.5) 0.241 s and scipy alone
2.50 s at -100000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-667 guard's pin that
psi(6, 2) stays with the interpreter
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
class TestAotPsi6_671(unittest.TestCase):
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
        # (mpmath polygamma(6, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(6,1);",
                 -726.0114797149845, 1),
                ("r=psi(6,2);",
                 -6.011479714984436, 1),
                ("r=psi(6,0.5);",
                 -92203.45792380303, 1),
                ("r=psi(6,-0.5);",
                 -43.457923803023284, 1),
                ("r=psi(6,0.1);",
                 -7200000373.781803, 1),
                ("r=psi(6,-0.1);",
                 7199998486.118967, 1),
                ("r=psi(6,3);",
                 -0.38647971498443534, 1),
                ("r=psi(6,-1.5);",
                 -1.318006107550035, 1),
                ("r=psi(6,-2.5);",
                 -0.1383581075500352, 1),
                ("r=psi(6,10);",
                 -0.0001601508710767886, 1),
                ("r=psi(6,16);",
                 -8.590996985078728e-06, 1),
                ("r=psi(6,15.5);",
                 -1.045379577165649e-05, 1),
                ("r=psi(6,100);",
                 -1.2364199496131948e-10, 1),
                ("r=psi(6,0.001);",
                 -7.199999999999998e+23, 1),
                ("r=psi(6,1e6);",
                 -1.2000036000042e-34, 1),
                ("r=psi(6,-1000000.5);",
                 -1.1999928000231e-34, 1),
                ("r=psi(6,1e-8);",
                 -7.199999999999999e+58, 1),
                ("r=psi(6,-1e-8);",
                 7.199999999999999e+58, 1),
                ("r=psi(6,123.456);",
                 -3.4724229737788596e-11, 1),
                ("r=psi(6,-3.7);",
                 -3283537.1093814913, 1),
                ("r=psi(6,0.25);",
                 -11796633.687743692, 1),
                ("r=psi(6,-0.25);",
                 11791071.073496904, 1),
                ("r=psi(6,0);", -math.inf, 0),
                ("r=psi(6,-0);", -math.inf, 0),
                ("r=psi(6,-1);", -math.inf, 0),
                ("r=psi(6,-2);", -math.inf, 0),
                ("r=psi(6,5e-324);", -math.inf, 0),
                ("r=psi(6,-5e-324);", math.inf, 0),
                ("r=psi(6,1e-60);", -math.inf, 0),
                ("r=psi(6,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(6,0/0);")
        self.check("r=psi(6,1/0);", -0.0)
        self.check("r=psi(6,-1/0);", -math.inf)
        # The one-argument psi(6) is the
        # digamma, still compiled.
        self.check("r=psi(6);", 1.7061176684318005,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(6,a); r=b(2);",
                   -6.011479714984436, ulp=1)
        self.check("a=[0.5;1]; b=psi(6,a); r=b(2);",
                   -726.0114797149845, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(6,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the expected value
        # is mpmath psi(6, psi(6, 0.5)) on the
        # exact first result.
        self.check("a=[0.5 1]; b=psi(6,a);"
                   " b=psi(6,b); r=b(1);",
                   118189.6184613652, ulp=1)
        self.check("a=zeros(0,3); b=psi(6,a);"
                   " r=size(b,2);", 3.0)
        # The order-5, order-4, order-3,
        # order-2, trigamma and digamma array
        # forms still compile.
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
        self.check("a=[1 2]; b=psi(6,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(6,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(6,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(7,2);")  # compiled since step 675
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=6; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(3+3,2);",
                   path="interpreter")
        self.check("r=psi(+6,2);",
                   path="interpreter")
        self.check("r=psi(6,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(6,1+0i);",
                   path="interpreter")
        self.check("r=psi(6,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(6,'a');",
                    "r=psi();",
                    "r=psi(6,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(6+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(6,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi6-671-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(6,1)), disp(psi(6,2)),"
                " disp(psi(6,0.5)), disp(psi(6,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-726.011", "-6.01148", "-92203.5",
                 "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(6,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-6.01148")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(6,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(6,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(6,x);"):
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
               " s=s+psi(6,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi6-671-") as td:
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
        print(f"psi(6,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
