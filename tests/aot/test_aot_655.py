#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for psi(2, x) polygamma (step 655).

MathWorks' psi(k, x) is the polygamma
function of order k, elementwise; the
k = 2 form is psi(2, x) =
-2 sum_{k>=0} 1 / (x + k)^3 for x > 0.
The digamma psi (step 551) and the
trigamma psi(1, x) (step 651) were
already compiled, so this order is the
next real scalar special in the family;
it was present in the interpreter as
scipy.special.polygamma(2, x) and
absent from aot.py by grep. This step
adds no builtin and no ext file; the
literal-order call psi(2, x) compiles
scalar, as taraz_psi2, and so does the
assignment array form b = psi(2, a)
with an array variable as the second
operand. psi(0, x), psi(3, x) and
higher orders, a non-literal order (a
variable or an expression holding 2
included), a complex or logical
operand, a string, a nested array
expression, a literal array, a wrong
arity and a second requested output
stay with the interpreter and its exact
answers and errors; the one-argument
psi(2) is the digamma and still
compiles through _CALL1. The value is
the recurrence psi2(x) = psi2(x + 1)
- 2 / x^3 up to x >= 16 and the
Bernoulli asymptotic series through
x^-20 in long double for x > 0, and
the reflection psi2(x) = psi2(1 - x)
- 2 pi^3 cos(pi x) / sin^3(pi x) for a
negative non-integer, the sine formed
on d = x - round(x), exact in long
double, and the cosine as
sin(pi (1/2 - |d|)), exact at
d = +-1/2, so the pole distance beside
a negative integer and the phase at a
large negative half-integer stay exact
(cosl(pi d) at d = +-1/2 would leave
the long-double pi error as a spurious
term near 1.55e-18, overwhelming the
true value near -1 / x^2 there),
rounded once at the end, with the
overflow beside a pole clamped at the
exact midpoint past DBL_MAX on both
sides. Specials as the interpreter:
psi(2, +-0) is -Inf, psi(2, x) at a
negative integer is -Inf, psi(2, Inf)
is -0, psi(2, -Inf) is -Inf, and a NaN
input keeps its sign. Sweep: 200,000
seeded points (seed 65511) across
central positive, (0, 2), tiny
positive, large positive, negative
central, near-pole, large negative,
negative half-integer, near-zero and
positive integer/half regimes, the
shipped helper extracted from aot.py
and built with cc -O2 -lm; 20,000 of
them (every tenth) checked against
mpmath polygamma(2, x) at 60 digits
(the exact reflection identity with
sin(pi d) and cos(pi d) formed on
d = x - round(x) directly at 60 digits
for x < -100, where mpmath's polygamma
is O(|x|) and pi x itself at 60 digits
would spoil a tiny half-integer value;
cross-checked against the direct form
on 200 points in (-100, 0) to 1.13e-60
relative), 19,995 exact and the rest
1 ulp, none over; the remaining
180,000 were not individually
mpmath-checked. On the 17,729 checked
points with x >= -2e6 the interpreter
(scipy) differs on 7,006, is over
1 ulp on 2,769 and at worst
27,753,707,465,508 ulp off
(x = -1971043.5, interpreter
-2.5599809587799854e-13 against the
true -2.5739930002484525e-13, the
compiled form exact there: scipy's
O(|x|) recurrence cancels the +-16
terms beside the poles at -0.5 and
0.5 against a result near 1e-13); the
other 2,271 checked points sit at
x < -2e6, where scipy's polygamma is
O(|x|) and was not called: measured on
this machine psi(2, -1000000.5) takes
the interpreter 0.025 s, psi(2,
-10000000.5) 0.312 s and scipy alone
2.745 s at -100000000.5, so a large
negative argument effectively hangs
the interpreter where the compiled
form answers at once. The
interpreter's behaviour is unchanged.
The step-551 guard's pin that
psi(2, 0.5) stays with the interpreter
and the step-651 guard's pin that
psi(2, 2) does are superseded by this
step and need their one-line updates
by the coordinator; the other 11 of
their 13 tests still pass. The pin
above that psi(3, x) stays with the
interpreter is superseded by step 659.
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
class TestAotPsi2_655(unittest.TestCase):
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
        # (mpmath polygamma(2, x) at 60 digits
        # on the exact double arguments),
        # ulp=1 where the compiled form may
        # sit 1 ulp off.
        for src, want, ulp in (
                ("r=psi(2,1);",
                 -2.4041138063191885, 1),
                ("r=psi(2,2);",
                 -0.4041138063191886, 1),
                ("r=psi(2,0.5);",
                 -16.82879664423432, 1),
                ("r=psi(2,-0.5);",
                 -0.82879664423432, 1),
                ("r=psi(2,0.1);",
                 -2001.8614573783436, 1),
                ("r=psi(2,-0.1);",
                 1996.798202956205, 1),
                ("r=psi(2,3);",
                 -0.15411380631918858, 1),
                ("r=psi(2,-1.5);",
                 -0.2362040516417274, 1),
                ("r=psi(2,-2.5);",
                 -0.1082040516417274, 1),
                ("r=psi(2,10);",
                 -0.011049834970802067, 1),
                ("r=psi(2,16);",
                 -0.004158010123958962, 1),
                ("r=psi(2,15.5);",
                 -0.004439518913277244, 1),
                ("r=psi(2,100);",
                 -0.00010100499983335, 1),
                ("r=psi(2,0.001);",
                 -2000000002.3976321, 1),
                ("r=psi(2,1e6);",
                 -1.0000010000005e-12, 1),
                ("r=psi(2,-1000000.5);",
                 -9.9999800000275e-13, 1),
                ("r=psi(2,1e-8);",
                 -2e+24, 1),
                ("r=psi(2,-1e-8);",
                 2e+24, 1),
                ("r=psi(2,123.456);",
                 -6.61444433639404e-05, 1),
                ("r=psi(2,-3.7);",
                 -68.89345468867354, 1),
                ("r=psi(2,0);", -math.inf, 0),
                ("r=psi(2,-0);", -math.inf, 0),
                ("r=psi(2,-1);", -math.inf, 0),
                ("r=psi(2,-2);", -math.inf, 0),
                ("r=psi(2,5e-324);", -math.inf, 0),
                ("r=psi(2,-5e-324);", math.inf, 0),
                ("r=psi(2,1e-103);", -math.inf, 0),
                ("r=psi(2,-1e-103);", math.inf, 0)):
            self.check(src, want, ulp=ulp)
        self.check("r=psi(2,0/0);")
        self.check("r=psi(2,1/0);", -0.0)
        self.check("r=psi(2,-1/0);", -math.inf)
        # The one-argument psi(2) is the
        # digamma, still compiled.
        self.check("r=psi(2);", 0.42278433509846713,
                   ulp=1)

    def test_array_forms(self):
        # Array variable as the second
        # operand, in place, a matrix shape
        # preserved, an empty array.
        self.check("a=[1 2]; b=psi(2,a); r=b(2);",
                   -0.4041138063191886, ulp=1)
        self.check("a=[0.5;1]; b=psi(2,a); r=b(2);",
                   -2.4041138063191885, ulp=1)
        self.check("a=[1 2;0.5 3]; b=psi(2,a);"
                   " r=b(2,2);", path="compiled")
        self.check("a=[1 2]; b=psi(2,a);"
                   " b=psi(2,b); r=b(1);",
                   path="compiled")
        self.check("a=zeros(0,3); b=psi(2,a);"
                   " r=size(b,2);", 3.0)
        # The trigamma and digamma array
        # forms still compile.
        self.check("a=[1 2]; b=psi(1,a); r=b(1);",
                   path="compiled")
        self.check("a=[1 2]; b=psi(a); r=b(1);",
                   path="compiled")
        # A nested array expression, a
        # literal array and a logical array
        # stay with the interpreter.
        self.check("a=[1 2]; b=psi(2,a+1); r=b(1);",
                   path="interpreter")
        self.check("b=psi(2,[1 2]); r=b(2);",
                   path="interpreter")
        self.check("a=[true false]; b=psi(2,a);"
                   " r=b(1);", path="interpreter")

    def test_fallbacks_and_errors(self):
        # Other orders, a non-literal order, a
        # complex or logical operand stay with
        # the interpreter and its exact
        # answers.
        self.check("r=psi(0,2);", path="interpreter")
        self.check("r=psi(3,2);")  # compiled since step 659
        self.check("k=2; r=psi(k,2);",
                   path="interpreter")
        self.check("r=psi(1+1,2);",
                   path="interpreter")
        self.check("r=psi(+2,2);",
                   path="interpreter")
        self.check("r=psi(2,true);",
                   path="interpreter")
        self.check("r=psi(true,2);",
                   path="interpreter")
        self.check("r=psi(2,1+0i);",
                   path="interpreter")
        self.check("r=psi(2,1+1i);",
                   path="interpreter")
        for src in ("r=psi('a',2);",
                    "r=psi(2,'a');",
                    "r=psi();",
                    "r=psi(2,2,3);",
                    "r=psi(-1,2);",
                    "r=psi(1.5,2);",
                    "r=psi(2+0i,2);",
                    "a=[1 2]; b=psi(a,2); r=b(1);",
                    "[a,b]=psi(2,2); r=a;"):
            with self.assertRaises(Exception, msg=src):
                run_aot(src, "r")
            with self.assertRaises(Exception, msg=src):
                run_source(src)
        self.check("psi=[10 20 30]; r=psi(2);", 20.0)

    def test_standalone(self):
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi2-655-sa-") as td:
            out = os.path.join(td, "prog")
            build_standalone(
                "disp(psi(2,1)), disp(psi(2,2)),"
                " disp(psi(2,0.5)), disp(psi(2,0))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(
                run.stdout.strip().splitlines(),
                ["-2.40411", "-0.404114", "-16.8288",
                 "-Inf"])
            build_standalone(
                "a=[1 2]; b=psi(2,a); disp(b(2))",
                out)
            run = subprocess.run([out], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0)
            self.assertEqual(run.stdout.strip(),
                             "-0.404114")

    _FOLD = (" c=mod(floor(pow2(y+10,10)),2147483647);"
             " h=mod(h*1000003+c,2147483647);")

    def test_seeded_batch(self):
        # 10,000 cases in each regime; the
        # fold quantizes to 1/1024, far above
        # the interpreter gap at these
        # arguments, so the fold agrees.
        for expr in ("x=1.11+mod(s,1793)/1000;"
                     " y=psi(2,x);",
                     "x=-2.41-mod(s,179)/1000;"
                     " y=psi(2,x);",
                     "x=10.11+mod(s,1793)/100;"
                     " y=psi(2,x);"):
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
               " s=s+psi(2,0.11+mod(k,179)/250);"
               " end r=s;")
        interp_value = float(
            run_source(src).env["r"].ravel()[0])
        with tempfile.TemporaryDirectory(
                prefix="taraz-aot-psi2-655-") as td:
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
        print(f"psi(2,x) hot loop: interpreter "
              f"{interp_ms:.1f} ms, binary "
              f"{binary_ms:.2f} ms, "
              f"{interp_ms / binary_ms:.1f}x"
              " (median of 5 interleaved)")
        self.assertLess(binary_ms, interp_ms)


if __name__ == "__main__":
    unittest.main()
