#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(7, x) polygamma (step 675).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 7 form is psi(7, x) =
5040 sum_{k>=0} 1 / (x + k)^8 for x > 0.
The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663), the
order-5 psi(5, x) (step 667) and the
order-6 psi(6, x) (step 671) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(7, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(7, x) compiles
scalar, as taraz_psi7, and so does the
assignment array form b = psi(7, a)
with an array variable as the second
operand. psi(0, x) through psi(6, x)
keep their existing routes; psi(8, x)
and higher orders, a non-literal order
(a variable or an expression holding 7
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(7) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi7(x) = psi7(x + 1)
+ 5040 / x^8 up to x >= 16 and the
Bernoulli asymptotic series through
x^-35 in long double for x > 0, and
the reflection psi7(x) =
16 pi^8 (17 + 180 cos^2(pi x)
+ 114 cos^4(pi x) + 4 cos^6(pi x))
/ sin^8(pi x) - psi7(1 - x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (only even powers stand in
the quotient, so the (-1)^round(x)
signs cancel), so the pole distance
beside a negative integer and the
phase at a large negative
half-integer stay exact, rounded once
at the end, with the overflow beside
a pole clamped at the exact midpoint
past DBL_MAX. The reflection
subtracts at most psi7(1) beside a
272 pi^8 floor, so its cancellation
is bounded and small and psi7 has no
real root. Specials as the
interpreter: psi(7, +-0) is +Inf,
psi(7, x) at a negative integer is
+Inf, psi(7, Inf) is +0, psi(7, -Inf)
is +Inf, and a NaN input keeps its
sign. Sweep: 200,000 seeded points
(seed 67511) across central positive,
(0, 2), tiny positive with
subnormal-adjacent inputs, large
positive, negative central, near-pole,
large negative, negative half-integer,
near-zero and positive integer/half
regimes, the shipped helper extracted
from aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath polygamma(7, x) at 60
digits (the exact reflection identity
with sin(pi d) and the cosine formed
as sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|); cross-checked
against the direct form on 200 points
in (-100, 0) to 1.1e-60 relative),
19,984 exact and the rest 1 ulp, none
over; the remaining 180,000 were not
individually mpmath-checked. On the
17,826 checked points with x >= -2e6
the interpreter (scipy) differs on
7,144, is over 1 ulp on 1,980 and at
worst 2,509 ulp off (a subnormal
result at x = 2.0299932809668227e45,
its 5.06838073e-315 against the true
5.068393124e-315; the worst normal
result is 1,273 ulp at
x = 2.1409961453925544e44); the other
2,174 checked points sit at x < -2e6,
where scipy's polygamma is O(|x|) and
was not called: measured on this
machine psi(7, -1000000.5) takes the
interpreter 0.030 s, psi(7,
-10000000.5) 0.289 s and scipy alone
2.57 s at -100000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-671 guard's pin that
psi(7, 2) stays with the interpreter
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
class TestAotPsi7_675(unittest.TestCase):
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
        # (mpmath polygamma(7, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(7,1);",
                 5060.54987523764, 1),
                ("r=psi(7,2);",
                 20.54987523763947, 1),
                ("r=psi(7,0.5);",
                 1290440.218185598, 1),
                ("r=psi(7,-0.5);",
                 2580680.218185598, 1),
                ("r=psi(7,0.1);",
                 504000002365.19116, 1),
                ("r=psi(7,-0.1);",
                 504000011739.0062, 1),
                ("r=psi(7,3);",
                 0.8623752376394704, 1),
                ("r=psi(7,-1.5);",
                 2580876.8711348437, 1),
                ("r=psi(7,-2.5);",
                 2580880.1741492436, 1),
                ("r=psi(7,10);",
                 0.00010051111598689363, 1),
                ("r=psi(7,16);",
                 3.3175536373474013e-06, 1),
                ("r=psi(7,15.5);",
                 4.170793229546973e-06, 1),
                ("r=psi(7,100);",
                 7.455359496158328e-12, 1),
                ("r=psi(7,0.001);",
                 5.04e+27, 1),
                ("r=psi(7,1e6);",
                 7.2000252000336e-40, 1),
                ("r=psi(7,-1000000.5);",
                 2580880.436371196, 1),
                ("r=psi(7,1e-8);",
                 5.039999999999999e+67, 1),
                ("r=psi(7,-1e-8);",
                 5.039999999999999e+67, 1),
                ("r=psi(7,123.456);",
                 1.6944056470952498e-12, 1),
                ("r=psi(7,-3.7);",
                 76905684.3055974, 1),
                ("r=psi(7,0.25);",
                 330302293.70901346, 1),
                ("r=psi(7,-0.25);",
                 330351842.14649963, 1),
                ("r=psi(7,0);", math.inf, 0),
                ("r=psi(7,-0);", math.inf, 0),
                ("r=psi(7,-1);", math.inf, 0),
                ("r=psi(7,-2);", math.inf, 0),
                ("r=psi(7,5e-324);", math.inf, 0),
                ("r=psi(7,-5e-324);", math.inf, 0),
                ("r=psi(7,1e-60);", math.inf, 0),
                ("r=psi(7,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(7,0/0);")
        self.check("r=psi(7,1/0);", 0.0)
        self.check("r=psi(7,-1/0);", math.inf)
        # The one-argument psi(7) is the
        # digamma, still compiled.
        self.check("r=psi(7);", 1.8727843350984672,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(7,a); r=b(2);",
                   20.54987523763947, ulp=1)
        self.check("a=[0.5;1]; b=psi(7,a); r=b(2);",
                   5060.54987523764, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(7,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the expected value
        # is mpmath psi(7, psi(7, 0.5)) on the
        # exact first result.
        self.check("a=[0.5 1]; b=psi(7,a);"
                   " b=psi(7,b); r=b(1);",
                   1.208282387046033e-40, ulp=1)
        self.check("a=zeros(0,3); b=psi(7,a);"
                   " r=size(b,2);", 3.0)
        # The order-6, order-5, order-4,
        # order-3, order-2, trigamma and
        # digamma array forms still compile.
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
        self.check("a=[1 2]; b=psi(7,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(7,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(7,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(8,2);")  # compiled since step 679
        self.check("r=psi(6,2);")  # compiled since step 671
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=7; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(3+4,2);",
                   path="interpreter")
        self.check("r=psi(+7,2);",
                   path="interpreter")
        self.check("r=psi(7,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(7,1+0i);",
                   path="interpreter")
        self.check("r=psi(7,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(7,'a');",
                    "r=psi();",
                    "r=psi(7,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(7+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(7,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi7-675-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(7,1)), disp(psi(7,2)),"
                " disp(psi(7,0.5)), disp(psi(7,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["5060.55", "20.5499",
                 "1.29044e+06", "Inf"])
            build_standalone(
                "a=[1 2]; b=psi(7,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "20.5499")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(7,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(7,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(7,x);"):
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
               " s=s+psi(7,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi7-675-") as td:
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
        print(f"psi(7,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
