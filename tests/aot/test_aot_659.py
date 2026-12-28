#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(3, x) polygamma (step 659).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 3 form is psi(3, x) =
6 sum_{k>=0} 1 / (x + k)^4 for x > 0.
The digamma psi (step 551), the
trigamma psi(1, x) (step 651) and the
order-2 psi(2, x) (step 655) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(3, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(3, x) compiles
scalar, as taraz_psi3, and so does the
assignment array form b = psi(3, a)
with an array variable as the second
operand. psi(0, x) and higher orders
(psi(4, x) compiled later, step 663,
its pin below updated in place), a
non-literal order (a
variable or an expression holding 3
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(3) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi3(x) = psi3(x + 1)
+ 6 / x^4 up to x >= 16 and the
Bernoulli asymptotic series through
x^-23 in long double for x > 0, and
the reflection psi3(x) =
2 pi^4 (1 + 2 cos^2(pi x)) / sin^4(pi x)
- psi3(1 - x) for a negative
non-integer, the sine formed on
d = x - round(x), exact in long
double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2, so the pole distance beside
a negative integer and the phase at a
large negative half-integer stay exact,
rounded once at the end, with the
overflow beside a pole clamped at the
exact midpoint past DBL_MAX. Specials
as the interpreter: psi(3, +-0) is
+Inf, psi(3, x) at a negative integer
is +Inf, psi(3, Inf) is +0,
psi(3, -Inf) is +Inf, and a NaN input
keeps its sign. Sweep: 200,000 seeded
points (seed 65911) across central
positive, (0, 2), tiny positive with
subnormal-adjacent inputs, large
positive, negative central, near-pole,
large negative, negative half-integer,
near-zero and positive integer/half
regimes, the shipped helper extracted
from aot.py and built with cc -O2 -lm;
20,000 of them (every tenth) checked
against mpmath polygamma(3, x) at 60
digits (the exact reflection identity
with sin(pi d) and cos(pi d) formed on
d = x - round(x) directly at 60 digits
for x < -100, where mpmath's polygamma
is O(|x|); cross-checked against the
direct form on 200 points in (-100, 0)
to 4.7e-61 relative), 19,989 exact and
the rest 1 ulp, none over; the
remaining 180,000 were not individually
mpmath-checked. On the 18,694 checked
points with x >= -2e6 the interpreter
(scipy) differs on 9,876, is over
1 ulp on 3,155 and at worst 8 ulp off
(x = -35.29725653788637, interpreter
796.3737027667668 against the true
796.3737027667659, the compiled form
exact there); the other 1,306 checked
points sit at x < -2e6, where scipy's
polygamma is O(|x|) and was not
called: measured on this machine
psi(3, -1000000.5) takes the
interpreter 0.036 s, psi(3,
-10000000.5) 0.258 s and scipy alone
2.640 s at -100000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-655 guard's pin that
psi(3, 2) stays with the interpreter
is superseded by this step and updated
in place; no psi(3, x) pin stood in
the step-551 or step-651 guards.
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
class TestAotPsi3_659(unittest.TestCase):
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
        # (mpmath polygamma(3, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(3,1);",
                 6.493939402266829, 1),
                ("r=psi(3,2);",
                 0.49393940226682914, 1),
                ("r=psi(3,0.5);",
                 97.40909103400244, 1),
                ("r=psi(3,-0.5);",
                 193.40909103400244, 1),
                ("r=psi(3,0.1);",
                 60004.51287679026, 1),
                ("r=psi(3,-0.1);",
                 60009.739014093764, 1),
                ("r=psi(3,3);",
                 0.11893940226682916, 1),
                ("r=psi(3,-1.5);",
                 194.59427621918763, 1),
                ("r=psi(3,-2.5);",
                 194.74787621918762, 1),
                ("r=psi(3,10);",
                 0.0023199013042898686, 1),
                ("r=psi(3,16);",
                 0.0005359612597642189, 1),
                ("r=psi(3,15.5);",
                 0.0005912808080750433, 1),
                ("r=psi(3,100);",
                 2.030199990001333e-06, 1),
                ("r=psi(3,0.001);",
                 6000000000006.469, 1),
                ("r=psi(3,1e6);",
                 2.000003000002e-18, 1),
                ("r=psi(3,-1000000.5);",
                 194.8181820680049, 1),
                ("r=psi(3,1e-8);",
                 5.999999999999999e+32, 1),
                ("r=psi(3,-1e-8);",
                 5.999999999999999e+32, 1),
                ("r=psi(3,123.456);",
                 1.0758864901317467e-06, 1),
                ("r=psi(3,-3.7);",
                 768.994649440866, 1),
                ("r=psi(3,0);", math.inf, 0),
                ("r=psi(3,-0);", math.inf, 0),
                ("r=psi(3,-1);", math.inf, 0),
                ("r=psi(3,-2);", math.inf, 0),
                ("r=psi(3,5e-324);", math.inf, 0),
                ("r=psi(3,-5e-324);", math.inf, 0),
                ("r=psi(3,1e-103);", math.inf, 0),
                ("r=psi(3,-1e-103);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(3,0/0);")
        self.check("r=psi(3,1/0);", 0.0)
        self.check("r=psi(3,-1/0);", math.inf)
        # The one-argument psi(3) is the
        # digamma, still compiled.
        self.check("r=psi(3);", 0.9227843350984671,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(3,a); r=b(2);",
                   0.49393940226682914, ulp=1)
        self.check("a=[0.5;1]; b=psi(3,a); r=b(2);",
                   6.493939402266829, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(3,a);"
                   " r=b(2,2);", path="compiled")
        self.check("a=[1 2]; b=psi(3,a);"
                   " b=psi(3,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(3,a);"
                   " r=size(b,2);", 3.0)
        # The trigamma, order-2 and digamma
        # array forms still compile.
        self.check("a=[1 2]; b=psi(1,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(2,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(a); r=b(1);",
                   path="compiled")
        # A nested array expression, a
        # literal array and a logical array
        # stay with the interpreter.
        self.check("a=[1 2]; b=psi(3,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(3,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(3,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(4,2);")  # compiled since step 663
        self.check("r=psi(2,2);")  # compiled since step 655
        self.check("k=3; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(2+1,2);",
                   path="interpreter")
        self.check("r=psi(+3,2);",
                   path="interpreter")
        self.check("r=psi(3,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(3,1+0i);",
                   path="interpreter")
        self.check("r=psi(3,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(3,'a');",
                    "r=psi();",
                    "r=psi(3,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(3+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(3,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi3-659-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(3,1)), disp(psi(3,2)),"
                " disp(psi(3,0.5)), disp(psi(3,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["6.49394", "0.493939", "97.4091",
                 "Inf"])
            build_standalone(
                "a=[1 2]; b=psi(3,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "0.493939")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=1.11+mod(s,1793)/1000;"
                     " y=psi(3,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(3,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(3,x);"):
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
               " s=s+psi(3,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi3-659-") as td:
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
        print(f"psi(3,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
