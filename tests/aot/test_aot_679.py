#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(8, x) polygamma (step 679).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 8 form is psi(8, x) =
-40320 sum_{k>=0} 1 / (x + k)^9 for
x > 0. The digamma psi (step 551), the
trigamma psi(1, x) (step 651), the
order-2 psi(2, x) (step 655), the
order-3 psi(3, x) (step 659), the
order-4 psi(4, x) (step 663), the
order-5 psi(5, x) (step 667), the
order-6 psi(6, x) (step 671) and the
order-7 psi(7, x) (step 675) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(8, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(8, x) compiles
scalar, as taraz_psi8, and so does the
assignment array form b = psi(8, a)
with an array variable as the second
operand. psi(0, x) through psi(7, x)
keep their existing routes; psi(9, x)
and higher orders, a non-literal order
(a variable or an expression holding 8
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(8) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi8(x) = psi8(x + 1)
- 40320 / x^9 up to x >= 16 and the
Bernoulli asymptotic series through
x^-36 in long double for x > 0, and
the reflection psi8(x) = psi8(1 - x)
- 128 pi^9 cos(pi x) (62
+ 192 cos^2(pi x) + 60 cos^4(pi x)
+ cos^6(pi x)) / sin^9(pi x)
for a negative non-integer, the sine
formed on d = x - round(x), exact in
long double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2 (the (-1)^round(x) signs of
cos(pi x) and sin^9(pi x) cancel), so
the pole distance beside a negative
integer and the phase at a large
negative half-integer stay exact,
rounded once at the end, with the
overflow beside a pole clamped at the
exact midpoint past DBL_MAX on both
sides. The reflection's two terms
cancel at the one root in each
negative interval; there psi8(1 - x)
is at most |psi8(1)| in magnitude, so
the cancellation's absolute floor is a
few long-double ulps of that, about
2e-15, and no relative claim stands
at the root itself. Specials as the
interpreter: psi(8, +-0) is -Inf,
psi(8, x) at a negative integer is
-Inf, psi(8, Inf) is -0, psi(8, -Inf)
is -Inf, and a NaN input keeps its
sign. Sweep: 200,000 seeded points
(seed 67911) across central positive,
(0, 2), tiny positive with
subnormal-adjacent inputs, large
positive, negative central, near-pole,
large negative, negative half-integer,
near-zero and positive integer/half
regimes, the shipped helper extracted
from aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath polygamma(8, x) at 60
digits (the exact reflection identity
with sin(pi d) and the cosine formed
as sin(pi (1/2 - |d|)) directly at 60
digits for x < -100, where mpmath's
polygamma is O(|x|); cross-checked
against the direct form on 200 points
in (-100, 0) to 6.7e-60 relative),
19,968 exact and the rest 1 ulp, none
over; the remaining 180,000 were not
individually mpmath-checked. On the
16,654 checked points with x >= -2e6
the interpreter (scipy) differs on
6,116, is over 1 ulp on 1,487 and at
worst 15,342 ulp off (a subnormal
result at x = 1.469745864991177e40,
its -2.390487e-318 against the true
-2.31469e-318; the worst normal
result is 506 ulp at
x = 5.111255887294863e38); the other
3,346 checked points sit at x < -2e6,
where scipy's polygamma is O(|x|) and
was not called: measured on this
machine scipy psi(8, -1000000.5)
answers -3.8433867635486563e-10 in
0.024 s and the same wrong value at
-10000000.5 in 0.244 s, against the
true -5.03995968016632e-45, so a
large negative argument effectively
hangs the interpreter and answers
wrong where the compiled form answers
at once. The interpreter's behaviour
is unchanged. The step-675 guard's
pin that psi(8, 2) stays with the
interpreter is superseded by this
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
class TestAotPsi8_679(unittest.TestCase):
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
                ("r=psi(8,1);",
                 -40400.97839874763, 1),
                ("r=psi(8,2);",
                 -80.97839874763488, 1),
                ("r=psi(8,0.5);",
                 -20644899.96176004, 1),
                ("r=psi(8,-0.5);",
                 -1059.9617600414265, 1),
                ("r=psi(8,0.1);",
                 -40320000017152.03, 1),
                ("r=psi(8,-0.1);",
                 40319999895799.055, 1),
                ("r=psi(8,3);",
                 -2.2283987476348854, 1),
                ("r=psi(8,-1.5);",
                 -11.146030731869933, 1),
                ("r=psi(8,-2.5);",
                 -0.5763846518699325, 1),
                ("r=psi(8,10);",
                 -7.353051793554838e-05, 1),
                ("r=psi(8,16);",
                 -1.4941420129846063e-06, 1),
                ("r=psi(8,15.5);",
                 -1.9406763077460417e-06, 1),
                ("r=psi(8,100);",
                 -5.244623445805812e-13, 1),
                ("r=psi(8,0.001);",
                 -4.0319999999999994e+31, 1),
                ("r=psi(8,1e6);",
                 -5.04002016003024e-45, 1),
                ("r=psi(8,-1000000.5);",
                 -5.03995968016632e-45, 1),
                ("r=psi(8,1e-8);",
                 -4.0319999999999995e+76, 1),
                ("r=psi(8,-1e-8);",
                 4.0319999999999995e+76, 1),
                ("r=psi(8,123.456);",
                 -9.645984419470519e-14, 1),
                ("r=psi(8,-3.7);",
                 -2047472534.0319576, 1),
                ("r=psi(8,0.25);",
                 -10569651520.043915, 1),
                ("r=psi(8,-0.25);",
                 10569108819.622774, 1),
                ("r=psi(8,0);", -math.inf, 0),
                ("r=psi(8,-0);", -math.inf, 0),
                ("r=psi(8,-1);", -math.inf, 0),
                ("r=psi(8,-2);", -math.inf, 0),
                ("r=psi(8,5e-324);", -math.inf, 0),
                ("r=psi(8,-5e-324);", math.inf, 0),
                ("r=psi(8,1e-60);", -math.inf, 0),
                ("r=psi(8,-1e-60);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(8,0/0);")
        self.check("r=psi(8,1/0);", -0.0)
        self.check("r=psi(8,-1/0);", -math.inf)
        # The one-argument psi(8) is the
        # digamma, still compiled.
        self.check("r=psi(8);", 2.01564147795561,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(8,a); r=b(2);",
                   -80.97839874763488, ulp=1)
        self.check("a=[0.5;1]; b=psi(8,a); r=b(2);",
                   -40400.97839874763, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(8,a);"
                   " r=b(2,2);", path="compiled")
        # In place twice; the first result's
        # rounding is amplified by the second
        # call, so agreement with the
        # interpreter within the harness's
        # 64 ulp is the check.
        self.check("a=[3 1]; b=psi(8,a);"
                   " b=psi(8,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(8,a);"
                   " r=size(b,2);", 3.0)
        # The order-7, order-6, order-5, order-4,
        # order-3, order-2, trigamma and
        # digamma array forms still compile.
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
        self.check("a=[1 2]; b=psi(8,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(8,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(8,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(9,2);")  # compiled since step 683
        self.check("r=psi(7,2);")  # compiled since step 675
        self.check("r=psi(6,2);")  # compiled since step 671
        self.check("r=psi(5,2);")  # compiled since step 667
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("r=psi(1,2);")  # compiled since step 651
        self.check("k=8; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(4+4,2);",
                   path="interpreter")
        self.check("r=psi(+8,2);",
                   path="interpreter")
        self.check("r=psi(8,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(8,1+0i);",
                   path="interpreter")
        self.check("r=psi(8,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(8,'a');",
                    "r=psi();",
                    "r=psi(8,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(8+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(8,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi8-679-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(8,1)), disp(psi(8,2)),"
                " disp(psi(8,0.5)), disp(psi(8,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-40401", "-80.9784",
                 "-2.06449e+07", "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(8,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-80.9784")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=2.11+mod(s,1793)/1000;"
                     " y=psi(8,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(8,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(8,x);"):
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
               " s=s+psi(8,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi8-679-") as td:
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
        print(f"psi(8,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
